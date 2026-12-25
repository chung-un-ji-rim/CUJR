"""업로드한 이미지를 WebP로 바꿔 용량을 줄인다 (글 이미지와 프로필 사진에서 같이 씀)."""
import io

from PIL import Image, ImageOps, UnidentifiedImageError

QUALITY = 80
METHOD = 2  # 압축 정성 0~6. 기본값 4보다 용량은 5%쯤 크지만 2배 이상 빠르다
MAX_SIDE = 16383  # WebP가 담을 수 있는 한 변의 최대 길이
# 이보다 크면 변환에 오래 걸리므로 원본을 그대로 쓴다 (픽셀 수, 움직이는 그림은 전체 프레임의 합)
MAX_PIXELS = 60_000_000
# PNG를 무손실로도 바꿔 비교하는 최대 픽셀 수
MAX_LOSSLESS_PIXELS = 4_000_000

THUMBNAIL_SIDE = 256  # 짧은 변. 프로필 사진은 화면에서 최대 112px로 보인다 (고해상도 화면은 2배 이상 필요)

MIME_TYPES = {
    "JPEG": "image/jpeg",
    "MPO": "image/jpeg",  # 일부 휴대폰이 찍는, 사진이 여러 장 든 JPEG
    "PNG": "image/png",
    "WEBP": "image/webp",
    "GIF": "image/gif",
}
EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}


def to_webp(data):
    """(이미지 데이터, MIME)을 돌려준다. 이미지가 아니면 ValueError.

    이미 WebP이거나, 바꿔도 작아지지 않거나, 너무 크면 원본을 그대로 돌려준다.
    """
    try:
        with Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP", "GIF")) as image:
            mime_type = MIME_TYPES[image.format]
            converted = None if mime_type == "image/webp" else _convert(image)
    except Image.DecompressionBombError:
        raise ValueError("이미지의 가로세로 크기가 너무 큽니다.")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, EOFError):
        raise ValueError("이미지 파일을 읽을 수 없습니다. 손상되지 않은 파일인지 확인해주세요.")

    if converted and len(converted) < len(data):
        return converted, "image/webp"
    return data, mime_type


def to_thumbnail(data, mime_type):
    """저장된 이미지를 작게 줄여 (이미지 데이터, MIME)으로 돌려준다. 움직이거나 줄일 수 없으면 원본 그대로."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            if getattr(image, "is_animated", False) or image.width * image.height > MAX_PIXELS:
                return data, mime_type
            icc_profile = None if image.mode == "CMYK" else image.info.get("icc_profile")
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGBA" if image.has_transparency_data else "RGB")
            # 화면에서 가운데를 정사각형으로 잘라 보여주므로 짧은 변을 기준으로 줄인다
            scale = THUMBNAIL_SIDE / min(image.size)
            if scale < 1:
                image = image.resize([round(side * scale) for side in image.size], Image.Resampling.LANCZOS)
            thumbnail = _save(image, quality=QUALITY, icc_profile=icc_profile)
    except (Image.DecompressionBombError, OSError, SyntaxError, ValueError, EOFError):
        return data, mime_type
    return (thumbnail, "image/webp") if len(thumbnail) < len(data) else (data, mime_type)


def _convert(image):
    animated = image.format in ("GIF", "PNG") and getattr(image, "is_animated", False)
    frames = image.n_frames if animated else 1
    if max(image.size) > MAX_SIDE or image.width * image.height * frames > MAX_PIXELS:
        return None
    return _convert_animation(image) if animated else _convert_still(image)


def _convert_still(image):
    if image.mode.startswith(("I", "F")):  # 16비트 이미지는 색이 망가질 수 있어 그대로 둔다
        return None

    is_png = image.format == "PNG"
    # CMYK용 색 프로필은 RGB로 바꾼 뒤에는 맞지 않는다
    options = {"icc_profile": None if image.mode == "CMYK" else image.info.get("icc_profile")}
    # 휴대폰 사진의 회전 정보는 WebP에 옮기지 않으므로 미리 돌려 둔다. 촬영 위치 같은 정보도 빠진다
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGBA" if image.has_transparency_data else "RGB")

    results = [_save(image, quality=QUALITY, **options)]
    if is_png and image.width * image.height <= MAX_LOSSLESS_PIXELS:  # 화면 캡처처럼 단순한 그림은 무손실이 더 작을 때가 많다
        results.append(_save(image, lossless=True, **options))
    return min(results, key=len)


def _convert_animation(image):
    durations = []
    for index in range(image.n_frames):
        image.seek(index)
        duration = int(image.info.get("duration", 0))
        durations.append(duration if duration > 10 else 100)  # 브라우저가 GIF를 재생하는 방식과 같게
    image.seek(0)

    # GIF: 없음 = 한 번만, 0 = 계속, n = n번 더. PNG와 WebP: 0 = 계속, n = n번
    loop = image.info.get("loop")
    if image.format == "GIF":
        loop = 1 if loop is None else loop and loop + 1
    return _save(
        image, save_all=True, duration=durations, loop=loop or 0, quality=QUALITY, allow_mixed=True
    )


def _save(image, **options):
    output = io.BytesIO()
    image.save(output, "WEBP", method=METHOD, **options)
    return output.getvalue()
