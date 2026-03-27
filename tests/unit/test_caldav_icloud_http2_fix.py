"""Test iCloud CalDAV HTTP/2 compatibility fix."""
import pytest
from unittest.mock import Mock, patch
from opti.domains.sync.caldav_client import CalDAVClient


def test_icloud_url_disables_http2():
    """Test that iCloud URLs trigger HTTP/2 disable workaround."""
    client = CalDAVClient(
        username="test@icloud.com",
        password="test-password",
        calendar_url="https://caldav.icloud.com"
    )
    
    mock_dav_client = Mock()
    mock_session = Mock()
    mock_session._disable_http2 = False
    mock_dav_client.session = mock_session
    mock_principal = Mock()
    
    with patch('caldav.DAVClient', return_value=mock_dav_client):
        with patch.object(mock_dav_client, 'principal', return_value=mock_principal):
            client.connect()
    
    assert mock_session._disable_http2 is True


def test_non_icloud_url_keeps_http2_default():
    """Test that non-iCloud URLs don't trigger HTTP/2 workaround."""
    client = CalDAVClient(
        username="test@example.com",
        password="test-password",
        calendar_url="https://caldav.example.com"
    )
    
    mock_dav_client = Mock()
    mock_session = Mock()
    mock_session._disable_http2 = False
    mock_dav_client.session = mock_session
    mock_principal = Mock()
    
    with patch('caldav.DAVClient', return_value=mock_dav_client):
        with patch.object(mock_dav_client, 'principal', return_value=mock_principal):
            client.connect()
    
    assert mock_session._disable_http2 is False


def test_icloud_protocol_error_retries_with_http11_session():
    """Test iCloud retry path recreates client with explicit HTTP/1.1-only session."""
    client = CalDAVClient(
        username="test@icloud.com",
        password="test-password",
        calendar_url="https://caldav.icloud.com",
    )

    first_client = Mock()
    first_session = Mock()
    first_session._disable_http2 = False
    first_client.session = first_session
    first_client.principal.side_effect = Exception("('Connection aborted.', OSError(90, 'Message too long'))")

    second_client = Mock()
    second_session = Mock()
    second_client.session = Mock()
    second_client.principal.return_value = Mock()

    with patch('caldav.DAVClient', side_effect=[first_client, second_client]):
        with patch('niquests.Session', return_value=second_session) as mock_session_ctor:
            client.connect()

    mock_session_ctor.assert_called_once_with(disable_http2=True, disable_http3=True)
    assert second_client.session is second_session
    assert client._principal is not None
    assert first_session._disable_http2 is True


def test_non_icloud_protocol_error_does_not_retry():
    """Non-iCloud connect errors should surface normally without iCloud-specific retry path."""
    from opti.core.errors import ValidationError
    
    client = CalDAVClient(
        username="test@example.com",
        password="test-password",
        calendar_url="https://caldav.example.com",
    )

    failing_client = Mock()
    failing_session = Mock()
    failing_session._disable_http2 = False
    failing_client.session = failing_session
    failing_client.principal.side_effect = Exception("('Connection aborted.', OSError(90, 'Message too long'))")

    with patch('caldav.DAVClient', return_value=failing_client):
        with pytest.raises(ValidationError):
            client.connect()

    assert failing_session._disable_http2 is False
