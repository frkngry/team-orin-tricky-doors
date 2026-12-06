import io, json, unittest
from unittest.mock import Mock
import numpy as np
from live_bridge import run, validate

class Tests(unittest.TestCase):
    def test_loop(self):
        g = Mock()
        a = np.zeros((900,1600,3), np.uint8)
        a[:,800:] = 255
        g.screenshot.return_value = a
        log = io.StringIO()
        def decide(o, frame):
            return dict(id=o["id"], **(dict(op="tap",xy=[5,6]) if not o["previous"]
                        else dict(op="drag",xy=[7,8],to=[9,10])))
        run(g, lambda:None, [("skip",lambda *_:None),("test",decide)],2,1,"train",log,0)
        g.tap.assert_called_once_with(5,6)
        g.drag.assert_called_once_with(7,8,9,10)
        rows = list(map(json.loads,log.getvalue().splitlines()))
        self.assertEqual(rows[4]["observation"]["previous"]["action"],rows[3]["decision"])

    def test_invalid(self):
        for id_,xy in [("old",[1,2]),("now",[1600,0]),("now",[1550,50]),("now",[True,2])]:
            with self.assertRaises(ValueError):
                validate(dict(id=id_,op="tap",xy=xy),"now")
