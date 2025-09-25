import json
import logging
from io import StringIO

from app.utils.logging import setup_logging, get_logger


def test_structured_logging_json_format(monkeypatch):
    # Ensure settings request JSON format
    from app.core.config import settings
    monkeypatch.setattr(settings, 'LOG_FORMAT', 'json')
    monkeypatch.setattr(settings, 'LOG_LEVEL', 'DEBUG')

    # Capture stdout
    stream = StringIO()
    handler = logging.StreamHandler(stream)
    root = logging.getLogger()
    root.handlers = []
    root.addHandler(handler)

    # Setup structlog
    setup_logging()

    logger = get_logger('test_logger')
    logger.info('test event', key='value', number=123)

    handler.flush()
    output = stream.getvalue().strip()
    assert output, 'No log output captured'

    # Should be valid JSON
    record = json.loads(output)
    assert record.get('event') == 'test event' or record.get('message') == 'test event'
    assert record.get('key') == 'value' or record.get('key') == 'value'
    assert 'time' in record or 'timestamp' in record
