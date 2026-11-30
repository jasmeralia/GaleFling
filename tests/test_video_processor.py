"""Tests for video processing."""

import subprocess
import tempfile
from pathlib import Path

import pytest
from PIL import Image

import src.core.video_processor as video_processor
from src.core.video_processor import (
    VideoInfo,
    _run_subprocess,
    convert_image_to_video,
    extract_thumbnail,
    get_ffmpeg_path,
    get_ffmpeg_version,
    get_video_info,
    process_video,
    validate_video,
)
from src.utils.constants import BLUESKY_SPECS, ONLYFANS_SPECS, TWITTER_SPECS


def _make_test_video(path: Path, width=320, height=240, duration=2, fps=10):
    """Create a minimal test video using ffmpeg."""
    ffmpeg = get_ffmpeg_path()
    _run_subprocess(
        [
            ffmpeg,
            '-y',
            '-f',
            'lavfi',
            '-i',
            f'color=c=red:size={width}x{height}:rate={fps}:d={duration}',
            '-f',
            'lavfi',
            '-i',
            'anullsrc=r=44100:cl=mono',
            '-t',
            str(duration),
            '-c:v',
            'libx264',
            '-crf',
            '28',
            '-preset',
            'ultrafast',
            '-c:a',
            'aac',
            '-b:a',
            '32k',
            '-shortest',
            str(path),
        ],
        timeout=30,
    )
    return path


@pytest.fixture
def small_mp4(tmp_path):
    """Create a small MP4 test video."""
    return _make_test_video(tmp_path / 'small.mp4')


@pytest.fixture
def large_mp4(tmp_path):
    """Create a larger resolution MP4 test video."""
    return _make_test_video(tmp_path / 'large.mp4', width=2560, height=1440, duration=2)


class TestGetFfmpegPath:
    def test_returns_valid_path(self):
        path = get_ffmpeg_path()
        assert Path(path).exists()


class TestGetFfmpegVersion:
    def test_parses_version(self, monkeypatch):
        monkeypatch.setattr('src.core.video_processor.get_ffmpeg_path', lambda: '/tmp/ffmpeg.exe')
        monkeypatch.setattr(
            subprocess,
            'run',
            lambda *_args, **_kwargs: subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout='ffmpeg version 7.1.1-custom Copyright\n',
                stderr='',
            ),
        )
        assert get_ffmpeg_version() == '7.1.1-custom'

    def test_returns_unknown_on_failure(self, monkeypatch):
        monkeypatch.setattr(
            'src.core.video_processor.get_ffmpeg_path',
            lambda: (_ for _ in ()).throw(RuntimeError('missing')),
        )
        assert get_ffmpeg_version() == 'unknown'


class TestRunSubprocess:
    def test_windows_uses_hidden_process_flags(self, monkeypatch):
        seen = {}

        class DummyStartupInfo:
            def __init__(self):
                self.dwFlags = 0
                self.wShowWindow = 0

        monkeypatch.setattr(video_processor.sys, 'platform', 'win32')
        monkeypatch.setattr(
            video_processor.subprocess, 'CREATE_NO_WINDOW', 0x08000000, raising=False
        )
        monkeypatch.setattr(
            video_processor.subprocess, 'STARTUPINFO', DummyStartupInfo, raising=False
        )
        monkeypatch.setattr(
            video_processor.subprocess, 'STARTF_USESHOWWINDOW', 0x00000001, raising=False
        )
        monkeypatch.setattr(video_processor.subprocess, 'SW_HIDE', 0, raising=False)

        def fake_run(cmd, **kwargs):
            seen['cmd'] = cmd
            seen['kwargs'] = kwargs
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout='', stderr='')

        monkeypatch.setattr(video_processor.subprocess, 'run', fake_run)

        _run_subprocess(['ffmpeg', '-version'], timeout=5)

        assert seen['cmd'] == ['ffmpeg', '-version']
        assert seen['kwargs']['creationflags'] == 0x08000000
        assert seen['kwargs']['capture_output'] is True
        assert seen['kwargs']['text'] is True
        assert seen['kwargs']['timeout'] == 5
        assert isinstance(seen['kwargs']['startupinfo'], DummyStartupInfo)


class TestGetVideoInfo:
    def test_reads_dimensions(self, small_mp4):
        info = get_video_info(small_mp4)
        assert info.width == 320
        assert info.height == 240

    def test_reads_duration(self, small_mp4):
        info = get_video_info(small_mp4)
        assert info.duration_seconds >= 1.5

    def test_reads_codec(self, small_mp4):
        info = get_video_info(small_mp4)
        assert info.codec == 'h264'

    def test_reads_file_size(self, small_mp4):
        info = get_video_info(small_mp4)
        assert info.file_size == small_mp4.stat().st_size

    def test_reads_frame_rate(self, small_mp4):
        info = get_video_info(small_mp4)
        assert info.frame_rate is None or info.frame_rate > 0


class TestValidateVideo:
    def test_valid_mp4(self, small_mp4):
        assert validate_video(small_mp4, TWITTER_SPECS) is None

    def test_missing_file(self, tmp_path):
        missing = tmp_path / 'nonexistent.mp4'
        assert validate_video(missing, TWITTER_SPECS) == 'VID-NOT-FOUND'

    def test_convertible_format_not_rejected(self, tmp_path):
        # AVI passes format check for Twitter (MP4-supporting platform) — ffmpeg converts it.
        # The fake content causes a corruption error, not a format error.
        bad = tmp_path / 'bad.avi'
        bad.write_bytes(b'fake')
        assert validate_video(bad, TWITTER_SPECS) == 'VID-CORRUPT'

    def test_corrupt_file(self, tmp_path):
        corrupt = tmp_path / 'corrupt.mp4'
        corrupt.write_bytes(b'not a video')
        assert validate_video(corrupt, TWITTER_SPECS) == 'VID-CORRUPT'


class TestProcessVideo:
    def test_small_video_passes_through(self, small_mp4):
        result = process_video(small_mp4, TWITTER_SPECS)
        assert result.meets_requirements
        assert result.path.exists()

    def test_large_video_resized(self, large_mp4):
        result = process_video(large_mp4, TWITTER_SPECS)
        assert result.meets_requirements
        assert result.processed_info.width <= TWITTER_SPECS.max_video_dimensions[0]
        assert result.processed_info.height <= TWITTER_SPECS.max_video_dimensions[1]

    def test_output_is_mp4(self, small_mp4):
        result = process_video(small_mp4, BLUESKY_SPECS)
        assert result.path.suffix == '.mp4' or result.path == small_mp4

    def test_progress_callback_called(self, small_mp4):
        progress_values = []
        result = process_video(small_mp4, TWITTER_SPECS, progress_cb=progress_values.append)
        assert result.meets_requirements
        assert 0 in progress_values
        assert 100 in progress_values

    def test_supported_video_within_limits_skips_reencode(self, tmp_path, monkeypatch):
        source = tmp_path / 'clip.mov'
        source.write_bytes(b'video-bytes')

        info = VideoInfo(
            width=1280,
            height=720,
            duration_seconds=30.0,
            codec='hevc',
            file_size=3 * 1024 * 1024,
            format_name='mov',
        )
        monkeypatch.setattr('src.core.video_processor.get_video_info', lambda _path: info)
        monkeypatch.setattr(
            'src.core.video_processor._run_subprocess',
            lambda *_args, **_kwargs: (_ for _ in ()).throw(
                AssertionError('ffmpeg should not run for no-op processing')
            ),
        )

        result = process_video(source, ONLYFANS_SPECS)

        assert result.path == source
        assert result.processed_info == info
        assert result.meets_requirements


class TestExtractThumbnail:
    def test_extracts_first_frame(self, small_mp4):
        thumb = extract_thumbnail(small_mp4)
        assert thumb is not None
        assert thumb.exists()
        assert thumb.suffix == '.png'

    def test_returns_none_on_failure(self, tmp_path):
        bad = tmp_path / 'bad.mp4'
        bad.write_bytes(b'not a video')
        assert extract_thumbnail(bad) is None

    def test_cleans_up_temp_file_when_subprocess_raises(self, small_mp4, monkeypatch):
        """A raised exception after the temp file is created must not leak it —
        only a non-zero returncode was cleaned up before this test existed."""
        created: list[Path] = []
        real_named_temp_file = tempfile.NamedTemporaryFile

        def tracking_named_temp_file(*args, **kwargs):
            handle = real_named_temp_file(*args, **kwargs)
            created.append(Path(handle.name))
            return handle

        monkeypatch.setattr(
            'src.core.video_processor.tempfile.NamedTemporaryFile', tracking_named_temp_file
        )
        monkeypatch.setattr(
            'src.core.video_processor._run_subprocess',
            lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError('ffmpeg exploded')),
        )

        assert extract_thumbnail(small_mp4) is None
        assert created and not created[0].exists()


class TestConvertImageToVideo:
    def test_static_image_converts_to_mp4(self, tmp_path):
        image_path = tmp_path / 'still.png'
        img = Image.new('RGB', (800, 1200), color='purple')
        img.save(image_path, 'PNG')

        output = convert_image_to_video(image_path, ONLYFANS_SPECS, duration_seconds=3)
        info = get_video_info(output)

        assert output.exists()
        assert output.suffix == '.mp4'
        assert info.duration_seconds >= 2.5
        assert info.width <= ONLYFANS_SPECS.max_video_dimensions[0]
        assert info.height <= ONLYFANS_SPECS.max_video_dimensions[1]


class TestParseFrameRate:
    def test_handles_fraction_and_float(self):
        assert video_processor._parse_frame_rate('30000/1001') == pytest.approx(29.97003, rel=1e-4)
        assert video_processor._parse_frame_rate('24') == 24.0

    def test_handles_empty_and_invalid_values(self):
        assert video_processor._parse_frame_rate(None) is None
        assert video_processor._parse_frame_rate('') is None
        assert video_processor._parse_frame_rate('0') is None
        assert video_processor._parse_frame_rate('0/0') is None
        assert video_processor._parse_frame_rate('30/0') is None
        assert video_processor._parse_frame_rate('not-a-rate') is None


class TestGetFfmpegVersionEdgeCases:
    def test_returns_unknown_when_version_output_empty(self, monkeypatch):
        monkeypatch.setattr('src.core.video_processor.get_ffmpeg_path', lambda: '/tmp/ffmpeg.exe')
        monkeypatch.setattr(
            'src.core.video_processor._run_subprocess',
            lambda *_args, **_kwargs: subprocess.CompletedProcess(
                args=[], returncode=0, stdout='', stderr=''
            ),
        )
        assert get_ffmpeg_version() == 'unknown'


class TestGetVideoInfoEdgeCases:
    def test_uses_ffprobe_json_when_available(self, tmp_path, monkeypatch):
        video = tmp_path / 'clip.mp4'
        video.write_bytes(b'video-bytes')

        monkeypatch.setattr('src.core.video_processor.get_ffmpeg_path', lambda: '/tmp/ffmpeg')
        monkeypatch.setattr('src.core.video_processor.get_ffprobe_path', lambda: '/tmp/ffprobe')

        probe_json = {
            'streams': [
                {
                    'width': 1920,
                    'height': 1080,
                    'codec_name': 'h264',
                    'avg_frame_rate': '30000/1001',
                }
            ],
            'format': {'duration': '12.5', 'format_name': 'mov,mp4,m4a,3gp,3g2,mj2'},
        }

        monkeypatch.setattr(
            'src.core.video_processor._run_subprocess',
            lambda *_args, **_kwargs: subprocess.CompletedProcess(
                args=[],
                returncode=0,
                stdout=__import__('json').dumps(probe_json),
                stderr='',
            ),
        )

        info = get_video_info(video)

        assert info.width == 1920
        assert info.height == 1080
        assert info.duration_seconds == 12.5
        assert info.codec == 'h264'
        assert info.format_name == 'mp4'
        assert info.frame_rate == pytest.approx(29.97003, rel=1e-4)

    def test_timeout_is_raised(self, tmp_path, monkeypatch):
        video = tmp_path / 'clip.mp4'
        video.write_bytes(b'video-bytes')

        monkeypatch.setattr('src.core.video_processor.get_ffmpeg_path', lambda: '/tmp/ffmpeg')
        monkeypatch.setattr('src.core.video_processor.get_ffprobe_path', lambda: '/tmp/ffmpeg')
        monkeypatch.setattr(
            'src.core.video_processor._run_subprocess',
            lambda *_args, **_kwargs: (_ for _ in ()).throw(
                subprocess.TimeoutExpired(cmd='ffmpeg', timeout=30)
            ),
        )

        with pytest.raises(subprocess.TimeoutExpired):
            get_video_info(video)


class TestValidateVideoEdgeCases:
    def test_invalid_format_when_mp4_not_supported(self, tmp_path):
        webm_only = video_processor.PlatformSpecs(
            platform_name='WebmOnly',
            max_image_dimensions=(100, 100),
            max_file_size_mb=1.0,
            supported_formats=['PNG'],
            max_text_length=1,
            supported_video_formats=['WEBM'],
            max_video_dimensions=(640, 360),
            max_video_file_size_mb=5.0,
            max_video_duration_seconds=30,
        )
        mp4 = tmp_path / 'clip.mp4'
        mp4.write_bytes(b'not-real-video')

        assert validate_video(mp4, webm_only) == 'VID-INVALID-FORMAT'

    def test_too_long_and_too_large(self, tmp_path, monkeypatch):
        video = tmp_path / 'clip.mp4'
        video.write_bytes(b'video-bytes')

        long_info = VideoInfo(
            width=1280,
            height=720,
            duration_seconds=(TWITTER_SPECS.max_video_duration_seconds or 140) + 1,
            codec='h264',
            file_size=1024,
            format_name='mp4',
        )
        monkeypatch.setattr('src.core.video_processor.get_video_info', lambda _path: long_info)
        assert validate_video(video, TWITTER_SPECS) == 'VID-TOO-LONG'

        large_info = VideoInfo(
            width=1280,
            height=720,
            duration_seconds=10,
            codec='h264',
            file_size=int((TWITTER_SPECS.max_video_file_size_mb + 1) * 1024 * 1024),
            format_name='mp4',
        )
        monkeypatch.setattr('src.core.video_processor.get_video_info', lambda _path: large_info)
        assert validate_video(video, TWITTER_SPECS) == 'VID-TOO-LARGE'


class TestConvertImageToVideoEdgeCases:
    def test_raises_for_non_positive_duration(self, tmp_path):
        image_path = tmp_path / 'still.png'
        Image.new('RGB', (640, 480), color='purple').save(image_path, 'PNG')

        with pytest.raises(ValueError, match='duration_seconds must be greater than zero'):
            convert_image_to_video(image_path, ONLYFANS_SPECS, duration_seconds=0)
