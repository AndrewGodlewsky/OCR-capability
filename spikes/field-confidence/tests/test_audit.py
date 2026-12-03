from spike3.audit import forbidden_calls


def test_native_network_allowlist_is_exact():
    allowed = 'connect(3, {sa_family=AF_INET, sin_port=htons(18083), sin_addr=inet_addr("127.0.0.1")}, 16) = 0'
    denied = [
        allowed.replace("18083", "443"),
        allowed.replace("127.0.0.1", "8.8.8.8"),
        'sendto(3, "payload", 7, 0, {sa_family=AF_INET6, sin6_port=htons(53)}, 28) = -1',
        'connect(3, {sa_family=AF_INET6, sin6_addr=inet_pton(AF_INET6, "::1")}, 28) = 0',
    ]
    assert forbidden_calls(allowed) == []
    assert forbidden_calls("\n".join(denied)) == denied
