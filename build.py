"""Package the original Worldfall DLL and the NML language adapter."""
import hashlib
import json
import re
import struct
import sys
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


def merge_language(resource):
    saved = (DOWNLOADS / 'cz.txt').read_text(encoding='utf-8-sig')
    translations = dict(filter(None, map(entry, saved.splitlines())))
    lines = []
    blank = []
    missing = {}
    keys = set()
    reused = set()
    for line in resource.splitlines():
        pair = entry(line)
        if pair:
            key, original = pair
            if key in keys:
                continue
            keys.add(key)
            value = translations.get(key) or original
            if translations.get(key):
                reused.add(key)
            if not value:
                missing[key] = f'{key} ='
            line = f'{key} = {value}'.rstrip()
        blank.append(f'{key} =' if pair else line)
        lines.append(line)
    if not keys:
        raise ValueError('简中资源为空')
    print(f'共 {len(keys)} 条，沿用 {len(reused)} 条，待翻译 {len(missing)} 条')
    (OUTPUT / 'template.txt').write_bytes(('\n'.join(blank) + '\n').encode())
    (OUTPUT / 'missing_cz.txt').write_bytes(''.join(line + '\n' for line in missing.values()).encode())
    return '\n'.join(lines) + '\n'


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


def build(source, publish=False):
    data = read_input(source)
    version, resource = inspect_dll(data)
    OUTPUT.mkdir(exist_ok=True)
    lang = merge_language(resource)
    (OUTPUT / 'cz.txt').write_bytes(lang.encode())
    manifest = json.loads((TEMPLATE / 'mod.json').read_text(encoding='utf-8-sig'))
    manifest['version'] = version
    target = OUTPUT / f'Worldfall-{version}-zh-CN.zip'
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
    if publish:
        import shutil
        for name in ('cz.txt', 'template.txt', 'missing_cz.txt'):
            shutil.copyfile(OUTPUT / name, DOWNLOADS / name)
        shutil.copyfile(target, DOWNLOADS / 'Worldfall-zh-CN.zip')
        if source.is_dir():
            Path('Worldfall.dll').write_bytes(data)
        (OUTPUT / 'version').write_text(version, encoding='utf-8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path, nargs='?', default=Path('Worldfall.dll'))
    parser.add_argument('--publish', action='store_true', help='同步仓库下载目录及 Release 输入')
    build(**vars(parser.parse_args()))
