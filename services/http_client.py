import requests
import time

def send_request(method, url, headers=None, body=None, timeout=15):
    start = time.time()
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            data=body,
            verify=False,
            timeout=timeout
        )
        error = None
    except requests.exceptions.RequestException as e:
        response = None
        error = str(e)

    end = time.time()
    elapsed_ms = int((end - start) * 1000)

    return response, error, elapsed_ms
