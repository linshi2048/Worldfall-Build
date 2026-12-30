"""Package the original Worldfall DLL and the NML language adapter."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

TEMPLATE = Path('template')
MOD = 'S3COND2_WORLDFALL'
OUTPUT = Path('dist')
DOWNLOADS = Path('downloads')


def inspect_dll(data):
    if not data.startswith(b'MZ'):
        raise ValueError('Worldfall.dll 无效。若为 Git LFS 指针，请先运行 git lfs pull')
    for symbol in (b'FirstPerson', b'WorldBoxMod', b'Lang', b'get_Folder', b'FirstPerson.lang.cz.txt'):
        if symbol + b'\0' not in data:
            raise ValueError(f'缺少 {symbol!r}，请检查 DLL 和语言框架兼容性')
    # Both editions put the release number in the UTF-16 build message.
    for match in re.finditer('Worldfall '.encode('utf-16le'), data):
        start = match.end()
        message = data[start:start + 100].decode('utf-16le', errors='replace')
        version = re.match(r'(\d+\.\d+\.\d+(?:[.\-][a-zA-Z0-9]+)*),? build\b', message)
        if version:
            break
    else:
        raise ValueError('无法识别 Worldfall 版本号')
    # Managed resources are prefixed with a 32-bit little-endian byte count.
    for match in re.finditer(rb'# Worldfall \(WorldBox', data):
        start = match.start()
        length = struct.unpack_from('<I', data, start - 4)[0]
        if start + length > len(data):
            continue
        resource = data[start:start + length]
        if re.search(rb'(?m)^@language = cz\r?$', resource):
            return version[1], resource.decode('utf-8-sig')
    raise ValueError('无法读取 DLL 中的简体中文资源')


def entry(line):
    if not line or line.startswith(('#', '@')):
        return None
    key, sep, value = (line + ' ').partition(' = ')
    if not sep:
        raise ValueError(f'无法识别的语言行 {line!r}')
    return key, value.strip()


def read_input(source):
    if source.is_dir():
        assets = [path for path in source.iterdir() if path.suffix.lower() in ('.dll', '.zip')]
        if len(assets) != 1:
            raise ValueError('每次 Release 请上传一个 Worldfall NML 压缩包或 DLL')
        source = assets[0]
    if source.suffix.lower() != '.zip':
        return source.read_bytes()
    with ZipFile(source) as archive:
        dlls = [info for info in archive.infolist() if Path(info.filename).name.lower() == 'worldfall.dll']
        if len(dlls) != 1:
            raise ValueError('压缩包内应包含一个 Worldfall.dll')
        return archive.read(dlls[0])


def parse(text, name, embedded=False):
    values = {}
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        pair = entry(line)
        if pair is None:
            continue
        key, value = pair
        if key in values:
            if embedded and values[key] == value:
                continue
            raise ValueError(f'{name}:{number} 重复 Key {key}')
        values[key] = value
    return values


def read_text(name):
    return (DOWNLOADS / name).read_text(encoding='utf-8-sig')


def validate(key, value):
    for label, pattern in [('占位符', r'\{\d+[^{}]*\}'), ('换行符', r'\\n'),
                           ('富文本标签', r'</?(?:b|color|i|size)(?:=[^>]+)?>')]:
        if Counter(re.findall(pattern, key)) != Counter(re.findall(pattern, value)):
            raise ValueError(f'{label}不匹配：{key}')
    stack = []
    for close, name in re.findall(r'<(/?)(b|color|i|size)(?:=[^>]+)?>', value):
        if not close:
            stack.append(name)
        elif not stack or stack.pop() != name:
            raise ValueError(f'标签嵌套错误：{key}')
    if stack:
        raise ValueError(f'标签未闭合：{key}')


def render(resource, values):
    lines = []
    seen = set()
    for line in resource.splitlines():
        pair = entry(line)
        if pair:
            key = pair[0]
            if key in seen:
                continue
            seen.add(key)
            line = f'{key} = {values.get(key, "")}'.rstrip()
        lines.append(line)
    return '\n'.join(lines) + '\n'


def prepare(data, extracting):
    version, resource = inspect_dll(data)
    original = parse(resource, 'DLL', embedded=True)
    if not original:
        raise ValueError('DLL 中没有语言条目')
    identity = {'version': version, 'sha256': hashlib.sha256(data).hexdigest()}
    full = parse(read_text('cz.txt'), 'cz.txt')
    marker = f"# Worldfall {version} SHA256 {identity['sha256']}"
    if extracting:
        values = {key: full.get(key) or default for key, default in original.items()}
    else:
        if json.loads(read_text('version.json')) != identity:
            raise ValueError('DLL 与提取记录不匹配，请先提取新版文本')
        blank = parse(read_text('template.txt'), 'template.txt')
        if any(blank.values()):
            raise ValueError('template.txt 应保留空白译文')
        for name, entries in [('template.txt', blank), ('cz.txt', full)]:
            diff = original.keys() ^ entries.keys()
            if diff:
                raise ValueError(f'{name} 与 DLL 的 Key 不一致：{sorted(diff)[:5]}')
        values = full
        pending = DOWNLOADS / 'missing_cz.txt'
        if pending.exists():
            submitted = read_text(pending.name)
            if not submitted.splitlines() or submitted.splitlines()[0] != marker:
                raise ValueError('缺译清单与当前 DLL 不匹配，请保留最新文件首行')
            for key, value in parse(submitted, pending.name).items():
                if key not in values:
                    raise ValueError(f'未知 Key：{key}')
                if value:
                    if values[key] and values[key] != value:
                        raise ValueError(f'两份文件译文冲突：{key}')
                    values[key] = value
        for key, value in values.items():
            if value:
                validate(key, value)
    missing = [key for key, value in values.items() if not value]
    print(f'Worldfall {version}，共 {len(values)} 条，已译 {len(values)-len(missing)} 条，缺译 {len(missing)} 条')
    if missing and not extracting:
        raise ValueError(f'仍有 {len(missing)} 条待翻译，示例：{missing[:5]}')
    files = {'cz.txt': render(resource, values), 'template.txt': render(resource, {}),
             'version.json': json.dumps(identity, indent=2) + '\n'}
    if extracting:
        files['missing_cz.txt'] = marker + '\n' + ''.join(f'{key} =\n' for key in missing)
    return version, files


def package(data, version, lang, revision):
    OUTPUT.mkdir(exist_ok=True)
    tag = f'v{version}-zh.{revision}'
    target = OUTPUT / f'Worldfall-{tag}.zip'
    manifest = json.loads((TEMPLATE / 'mod.json').read_text(encoding='utf-8-sig'))
    manifest['version'] = version
    dll_path = f'{MOD}/Assemblies/Worldfall.dll'
    with ZipFile(target, 'w') as archive:
        # Fixed timestamps keep repeated builds from adding redundant LFS objects.
        def add(path, content):
            info = ZipInfo(path)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=1)

        add(dll_path, data)
        for name in ('WorldfallLangPath.cs', 'icon.png', 'LICENSE.txt'):
            add(f'{MOD}/{name}', (TEMPLATE / name).read_bytes())
        add(f'{MOD}/mod.json', json.dumps(manifest, ensure_ascii=False, indent=2))
        add(f'{MOD}/lang/cz.txt', lang)
    with ZipFile(target) as archive:
        if archive.testzip() or archive.read(dll_path) != data:
            raise ValueError('安装包校验失败')
    print(f'{target}  DLL SHA256 {hashlib.sha256(data).hexdigest()}')
    (OUTPUT / 'tag').write_text(tag, encoding='utf-8')
    (DOWNLOADS / 'Worldfall-zh-CN.zip').write_bytes(target.read_bytes())


def process(command, source, revision=None):
    data = read_input(source)
    version, files = prepare(data, command == 'extract')
    if command == 'check':
        return
    if command == 'package':
        package(data, version, files['cz.txt'], revision)
    else:
        if source != Path('Worldfall.dll'):
            Path('Worldfall.dll').write_bytes(data)
        (DOWNLOADS / 'Worldfall-zh-CN.zip').unlink(missing_ok=True)
    for name, content in files.items():
        (DOWNLOADS / name).write_bytes(content.encode())
    if command == 'package':
        (DOWNLOADS / 'missing_cz.txt').unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('extract', 'check', 'package'), default='extract', nargs='?')
    parser.add_argument('source', type=Path, nargs='?', default=Path('Worldfall.dll'))
    parser.add_argument('--revision', type=int)
    args = parser.parse_args()
    if args.command != 'extract' and args.source != Path('Worldfall.dll'):
        parser.error('校验和发布使用仓库根目录的 DLL')
    if args.command == 'package' and args.revision is None:
        parser.error('发布时必须指定 --revision')
    try:
        process(**vars(args))
    except ValueError as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
