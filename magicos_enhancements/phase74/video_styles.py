"""Copies of Photo's frame styles for Video: lens, resolution and frame rate instead of aperture, shutter speed and ISO.
DadaVideoFrame fills @{speed} with the resolution and @{iso} with the frame rate for every style below video_watermarks."""
import json
import zipfile

PHOTO, VIDEO = 'assets/watermarks/', 'assets/video_watermarks/'
TEXTS = {
    '@exif=@{focal}mm  f/@{aperture}  @{speed}s  ISO@{iso}': '@exif=@{focal}mm  @{speed}  @{iso}fps',
    '@exif=@{focal}mm  ISO@{iso}  f/@{aperture}  @{speed}s': '@exif=@{focal}mm  @{speed}  @{iso}fps',
    '@exif=f/@{aperture}  @{speed}s': '@exif=@{speed}  @{iso}fps',
    '@exif=@{focal}mm  ISO @{iso}': '@exif=@{focal}mm',
    '@exif=f/@{aperture}': '@exif=@{speed}',
    '@exif=@{speed}s': '@exif=@{iso}fps',
}
# What Photo offers on this phone: the app's own styles for it, and those that Photo has downloaded (cloud_styles).
SHOWN = {'classic': range(17, 24), 'film': range(12, 17), 'leica': (1, 3, 4, 5), 'standard': (6, 7, 8), 'tag': (9, 10, 11)}
VERSION = 20
LABELS = {'S': 'RES', 'ISO': 'FPS'}
UNSUPPORTED = ['8K', '120hz', 'log', 'slowmotion', 'mimoji']   # as in Xiaomi's own video styles


def texts(view):
    return [child.get('text') for child in view.get('childViews', [])]


def adapt(view):
    """Change one layout in place. Four fields become three, the one for ISO goes together with the line before it."""
    children = view.get('childViews', [])
    shown = texts(view)
    if '@exif=ISO@{iso}' in shown:
        at = shown.index('@exif=ISO@{iso}')
        first = at - 1 if at and 'line' in children[at - 1].get('id', '') else at
        del children[first:at + 1]
    elif {'F', '@exif=@{aperture}'} <= set(shown):                         # labels in one row: F 1.6 S 1/50 ISO 100
        children[shown.index('S')]['margin_left'] = children[shown.index('F')].get('margin_left', '0dp')
        view['childViews'] = [c for c in children if c.get('text') not in ('F', '@exif=@{aperture}')]
        relabel(view)
    elif {'@exif=@{aperture}', '@exif=@{speed}', '@exif=@{iso}'} <= set(shown):          # three bare values
        children[shown.index('@exif=@{aperture}')]['text'] = '@exif=@{focal}mm'
        children[shown.index('@exif=@{iso}')]['text'] = '@exif=@{iso}fps'
    else:                                                                  # value above its label, one column each
        view['childViews'] = [c for c in children if set(texts(c)) != {'F', '@exif=@{aperture}'}]
        if any(t in shown for t in ('@exif=@{speed}', '@exif=@{iso}')):
            relabel(view)
    if view.get('text') in TEXTS:
        view['text'] = TEXTS[view['text']]
    for child in view.get('childViews', []):
        adapt(child)


def relabel(view):
    for child in view['childViews']:
        child['text'] = LABELS.get(child['text'], child['text']) if 'text' in child else None
        if child['text'] is None:
            del child['text']


def adapt_meta(meta):
    meta.update(reminder='@wm_common_video_reminder_v1', reminder_not_support_mode=UNSUPPORTED, exclude_cases=['livephoto'],
                include_cases=['raw', 'thirdparty', 'mimoji', 'showexternal'])


def photo_styles(apk, cloud):
    """{path below the styles folder: content}. The downloaded folders contain the user's settings, which stay out."""
    files = {}
    for path in cloud.rglob('*'):
        if path.is_file() and 'userData' not in path.parts:
            files[path.relative_to(cloud).as_posix()] = path.read_bytes()
    with zipfile.ZipFile(apk) as source:
        for name in source.namelist():
            group, _, rest = name.removeprefix(PHOTO).partition('/')
            style = rest.partition('/')[0]
            if name.startswith(PHOTO) and group in SHOWN and (not style.isdigit() or int(style) in SHOWN[group]):
                files[f'{group}/{rest}'] = source.read(name)
    return files


def video_styles(apk, cloud):
    """{name in the apk: content} for all styles that Video does not have yet."""
    added = {VIDEO + 'version': str(VERSION).encode()}
    with zipfile.ZipFile(apk) as source:
        there = set(source.namelist())
        reminder = json.loads(source.read(VIDEO + 'standard/125/i18n.json'))
    reminder = {key: value for key, value in reminder.items() if 'reminder' in key}
    for name, data in photo_styles(apk, cloud).items():
        if VIDEO + name in there:
            continue
        if name.count('/') == 2 and name.endswith('.json'):
            content = json.loads(data)
            if 'metadata' in content:
                adapt_meta(content['metadata'])
            for layouts in content.get('layout_group', []):
                for views in layouts.values():
                    for view in views:
                        adapt(view)
            if name.endswith('i18n.json'):
                content.update(reminder)
            data = json.dumps(content, ensure_ascii=False).encode()
            if any(old in data.decode() for old in ('@{aperture}', '@{speed}s', 'ISO@')):
                raise RuntimeError(f'{name}: exposure text left')
        added[VIDEO + name] = data
    return added
