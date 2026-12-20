import os
from unittest.mock import MagicMock

import pytest

from geth.chain import get_live_data_dir, get_sepolia_data_dir
from geth.exceptions import PyGethValueError
from geth.reset import hard_reset_chain, soft_reset_chain


def test_hard_reset_chain_removes_files_and_dirs(tmp_path):
    data_dir = str(tmp_path)
    for d in ("chaindata", "dapp", "nodes"):
        os.makedirs(os.path.join(data_dir, d))
    for f in ("nodekey", "geth.ipc", "history"):
        with open(os.path.join(data_dir, f), "w") as fh:
            fh.write("x")

    hard_reset_chain(data_dir)

    for entry in ("chaindata", "dapp", "nodes", "nodekey", "geth.ipc", "history"):
        assert not os.path.exists(os.path.join(data_dir, entry))


def test_hard_reset_chain_guards_live_and_sepolia():
    with pytest.raises(PyGethValueError, match="allow_live=True"):
        hard_reset_chain(get_live_data_dir())

    with pytest.raises(PyGethValueError, match="allow_testnet=True"):
        hard_reset_chain(get_sepolia_data_dir())


def test_soft_reset_chain_without_suffix_args(monkeypatch, tmp_path):
    captured = {}

    def fake_spawn_geth(geth_kwargs):
        captured["kwargs"] = dict(geth_kwargs)
        proc = MagicMock()
        proc.communicate.return_value = (b"Removing chaindata...", b"")
        return ["geth"], proc

    monkeypatch.setattr("geth.reset.spawn_geth", fake_spawn_geth)
    soft_reset_chain(data_dir=str(tmp_path))

    assert captured["kwargs"]["suffix_args"] == ["removedb"]


def test_soft_reset_chain_guards_live_and_sepolia():
    with pytest.raises(PyGethValueError, match="allow_live=True"):
        soft_reset_chain(data_dir=get_live_data_dir())

    with pytest.raises(PyGethValueError, match="allow_testnet=True"):
        soft_reset_chain(data_dir=get_sepolia_data_dir())
