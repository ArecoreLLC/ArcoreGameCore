import unittest, sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from beat_trim import beat_trim
from shot_motion import alternating_motion

class TestVideoTools(unittest.TestCase):
    def test_trim(self):
        for fps,bpm in [(24,107.79),(30,120),(60,90)]:
            src=beat_trim(50,200,70,503,fps,bpm)
            self.assertTrue(50<=src<=180)
            period=fps*60/bpm
            self.assertLessEqual(abs(503-src-round((503-src)/period)*period),.5)
        self.assertEqual(beat_trim(6,5,5,50,30,120),6)
        with self.assertRaises(ValueError):beat_trim(3,4,5,50,30,120)
    def test_motion(self):
        ramp=np.tile(np.arange(32),(12,1))
        pan=np.stack([np.roll(ramp,i,axis=1) for i in range(16)])
        self.assertFalse(alternating_motion(pan)[0])
        self.assertFalse(alternating_motion(pan*0)[0])
        self.assertTrue(alternating_motion(np.tile(pan[:2],(8,1,1)))[0])

if __name__=='__main__':unittest.main()
