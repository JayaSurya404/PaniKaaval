import io
import zipfile
from unittest.mock import Mock

import pytest

from scripts.cloud_site import package, require_free


@pytest.mark.parametrize("plan,status", [
    ("FREE", "ACTIVE"), ("PAID", "ACTIVE"), ("FREE", "EXPIRED"),
    ("FREE", "NOT_STARTED"), (None, None),
])
def test_free_plan_gate(plan, status):
    session = Mock()
    session.client.return_value.get_account_plan_state.return_value = {
        "accountPlanType": plan, "accountPlanStatus": status
    }
    if (plan, status) == ("FREE", "ACTIVE"):
        require_free(session)
    else:
        with pytest.raises(RuntimeError):
            require_free(session)


def test_manual_amplify_zip(tmp_path):
    with pytest.raises(ValueError):
        package(tmp_path)
    (tmp_path / "index.html").write_text("demo")
    (tmp_path / "_next").mkdir()
    (tmp_path / "_next/app.js").write_text("demo")
    with zipfile.ZipFile(io.BytesIO(package(tmp_path))) as site:
        assert set(site.namelist()) == {"index.html", "_next/app.js"}
    (tmp_path / ".env").write_text("test")
    with pytest.raises(ValueError):
        package(tmp_path)
