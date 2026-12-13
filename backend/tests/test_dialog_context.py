import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app.db.sqlite import SqliteDialogsRepository
from app.dialog_processing import process_message
from app.agent.history import read_history

class DialogContextTests(unittest.TestCase):
    def test_persistent_context_and_isolation(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = SqliteDialogsRepository(Path(directory)/'dialogs.db')
            a = repo.create('A').id
            b = repo.create('B').id
            spec = {'metrics':['headcount'], 'enterprise':['ТМК']}
            with patch('app.dialog_processing.dialogs_repository', return_value=repo), patch('app.dialog_processing.ask', return_value={'answer':'1876','metric_spec':spec}) as ask:
                first = repo.append(a,'user','Численность ТМК',status='pending')
                process_message(a,first.sort,first.message)
                second = repo.append(a,'user','А за 2025?',status='pending')
                process_message(a,second.sort,second.message)
                self.assertEqual(read_history(ask.call_args.args[1])[1],spec)
                other = repo.append(b,'user','Новый вопрос',status='pending')
                process_message(b,other.sort,other.message)
                self.assertEqual(ask.call_args.args[1],[])
