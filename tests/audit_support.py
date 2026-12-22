import time


def wait_export(manager, *, failure=False):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if manager.audit.last_error if failure else not manager.store.outbox_count():
            return
        time.sleep(0.01)
    raise AssertionError(f'audit pending={manager.store.outbox_count()}, error={manager.audit.last_error}')
