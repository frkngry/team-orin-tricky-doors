import unittest
from unittest.mock import patch
import numpy as np
import team_policy, team_lights, team_preview, team_queens
from live_bridge import validate

class TeamTests(unittest.TestCase):
    def setUp(self):
        self.obs = dict(id="demo/0", candidates=[[100,200],[400,300]])
        self.b = np.zeros((900,1600,3), np.uint8)

    def test_rank(self):
        with patch.object(team_policy,"score",return_value=[0,9]):
            a = team_policy.decide(self.obs,self.b)
            self.assertEqual(validate(a,"demo/0"),("tap",[400,300]))

    def test_bad_score(self):
        with patch.object(team_policy,"score",return_value=[float("nan"),1]):
            with self.assertRaises(ValueError):
                team_policy.decide(self.obs,self.b)

    def test_preview(self):
        with patch.object(team_lights,"locate",return_value=None), patch.object(team_policy,"score",return_value=[0,9]):
            self.assertEqual(team_preview.decide(self.obs,self.b)["op"],"wait")

    def test_lights(self):
        self.b[200:300,400:700]=255
        self.b[100:400,500:600]=255
        with patch.object(team_lights,"locate",return_value=((400,100,300,300),3,3)):
            a=team_lights.decide(self.obs,self.b)
            self.assertEqual(validate(a,"demo/0"),("tap",[550,250]))

    def test_queens(self):
        board={(1,4),(2,6),(3,8),(4,3),(5,7),(7,2),(7,7),(8,5)}
        self.assertEqual(team_queens.solve({1:4,7:7},board),(4,8,1,3,6,2,7,5))
