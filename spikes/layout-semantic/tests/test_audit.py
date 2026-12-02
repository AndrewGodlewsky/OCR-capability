from spike2.audit import forbidden_calls


def test_native_external_calls_are_distinct_from_internal_model_transport():
    lines = [
        'connect(5, {sa_family=AF_INET, sin_port=htons(443), sin_addr=inet_addr("8.8.8.8")}, 16) = -1 ENETUNREACH',
        'connect(6, {sa_family=AF_INET, sin_port=htons(18081), sin_addr=inet_addr("127.0.0.1")}, 16) = 0',
        "socket(AF_INET, SOCK_STREAM, IPPROTO_TCP) = 5",
        'connect(7, {sa_family=AF_UNIX, sun_path="/tmp/test"}, 32) = 0',
        'connect(9, {sa_family=AF_INET6, sin6_addr=inet_pton(AF_INET6, "2001:db8::1")}, 28) = -1',
    ]
    assert forbidden_calls("\n".join(lines)) == [lines[0], lines[4]]
