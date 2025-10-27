#!/usr/bin/env python3
# Copyright (c) 2020-2022 The Bitcoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Test dataenvelopes functionality"""
from test_framework.messages import (
    CTxOut,
    MAX_DATACARRIER_RELAY,
)
from test_framework.script import (
    CScript,
    OP_RETURN,
)
from test_framework.test_framework import BitcoinTestFramework
from test_framework.test_node import TestNode
from test_framework.util import (
    assert_equal,
    assert_raises_rpc_error,
)
from test_framework.wallet import MiniWallet

from random import randbytes

# TODO currently just a copy of DataCarrierTest
class DataEnvelopesTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 1
        self.extra_args = [
            [], # default is uncapped (how it started)
        ]

    def test_null_data_transaction(self, node: TestNode, data, outputs: int, success: bool, expected_error = "datacarrier") -> None:
        tx = self.wallet.create_self_transfer(fee_rate=0)["tx"]
        data = [] if data is None else [data]
        for i in range(outputs): # repeated data in each output
            tx.vout.append(CTxOut(nValue=0, scriptPubKey=CScript([OP_RETURN] + data)))
        
        tx.vout[0].nValue -= tx.get_vsize()  # simply pay 1sat/vbyte fee
        tx_hex = tx.serialize().hex()

        if success:
            self.wallet.sendrawtransaction(from_node=node, tx_hex=tx_hex)
            assert tx.txid_hex in node.getrawmempool(True), f'{tx_hex} not in mempool'
        else:
            assert_raises_rpc_error(-26, expected_error, self.wallet.sendrawtransaction, from_node=node, tx_hex=tx_hex)

    def run_test(self):
        self.wallet = MiniWallet(self.nodes[0])

        extremely_long_data = randbytes(MAX_DATACARRIER_RELAY - 200)
        over_maximum_data = randbytes(MAX_DATACARRIER_RELAY)

        one_byte = randbytes(1)
        zero_bytes = randbytes(0)

        assert_equal(self.nodes[0].getmempoolinfo()["dataenvelopesaccept"], 1)
        assert_equal(self.nodes[0].getmempoolinfo()["dataenvelopessizelimit"], 0)

        # uncapped limits tests

        self.log.info("Testing a null data transaction succeeds regardless of size.")
        # self.test_null_data_transaction(node=self.nodes[0], data=extremely_long_data, outputs=1, success=True)
        self.test_null_data_transaction(node=self.nodes[0], data=over_maximum_data, outputs=1, success=False, expected_error="tx-size")

        self.log.info("Testing limits for null data outputs in a transaction.")
        # self.test_null_data_transaction(node=self.nodes[0], data=None, outputs=int(MAX_DATACARRIER_RELAY/100), success=True)
        self.test_null_data_transaction(node=self.nodes[0], data=None, outputs=int(MAX_DATACARRIER_RELAY/10), success=False, expected_error="tx-size")

        self.log.info("Testing a null data transaction with no data.")
        self.test_null_data_transaction(node=self.nodes[0], data=None, outputs=1, success=True)

        self.log.info("Testing a null data transaction with zero bytes of data.")
        self.test_null_data_transaction(node=self.nodes[0], data=zero_bytes, outputs=1, success=True)

        self.log.info("Testing a null data transaction with one byte of data.")
        self.test_null_data_transaction(node=self.nodes[0], data=one_byte, outputs=1, success=True)



if __name__ == '__main__':
    DataEnvelopesTest(__file__).main()
