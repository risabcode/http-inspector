def generate_curl(method, url, headers, body):
    cmd = [f"curl -X {method} '{url}'"]

    for k, v in headers.items():
        cmd.append(f"-H '{k}: {v}'")

    if body:
        cmd.append(f"--data '{body}'")

    return " \\\n  ".join(cmd)
