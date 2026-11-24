from pathlib import Path
from unittest.mock import patch
from cyclescope.service import media


def test_selection_reuse_requires_identical_content_and_range(tmp_path):
    source=tmp_path/'upload';video=tmp_path/'video.mp4';source.write_bytes(b'source')
    def encode(*args,**kwargs):video.write_bytes(b'encoded')
    with patch.object(media.execution,'run',side_effect=encode) as run:
        media.extract(source,video,0,10);media.extract(source,video,0,10)
        assert run.call_count==1
        video.write_bytes(b'partial or edited')
        media.extract(source,video,0,10);assert run.call_count==2
        media.extract(source,video,1,10);assert run.call_count==3
        source.write_bytes(b'new source')
        media.extract(source,video,1,10);assert run.call_count==4
