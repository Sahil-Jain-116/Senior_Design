import json
import math
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from convoy_vision import LeaderEstimator
from convoy_navigation import ConvoyNavigator
from convoy_web import Session, parse_uwb
from vision import Intrinsics
from navigation import Geometry, Pose, Tuning

LAYOUT=json.loads((ROOT/"convoy_geometry.json").read_text())


def measurement(mm):
    return dict(state="valid",status=0,age_ms=0,mm=round(mm),signal_kcps=5000,ambient_kcps=20,sigma_mm=2)


class ConvoyTests(unittest.TestCase):
    def setUp(self):
        self.est=LeaderEstimator(Intrinsics.load(None),LAYOUT)
        self.k,self.d=self.est.intrinsics.scaled(640,480)

    def test_each_face_and_rear_pair_resolve_same_body_origin(self):
        for ids,angle in [([3],10),([4],-15),([3,4],0),([0],105),([1],-105),([3,0],40)]:
            with self.subTest(ids=ids):
                rv=np.array([0.,math.radians(angle),0.])
                origin=np.array([.015,0,.58])
                image={i:cv2.projectPoints(self.est.mounts[i][0],rv,origin,self.k,self.d)[0].reshape(4,2) for i in ids}
                pose=self.est.fit(image,self.k,self.d)
                self.assertIsNotNone(pose)
                np.testing.assert_allclose(pose.tvec.ravel(),origin,atol=.001)
                self.assertAlmostEqual(pose.yaw_deg,angle,delta=.2)

    def test_real_decoder_reads_both_rear_markers(self):
        image=np.full((480,640),255,np.uint8)
        dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
        for i,x in [(4,197),(3,362)]:
            image[200:281,x:x+81]=cv2.aruco.generateImageMarker(dictionary,i,81)
        for flipped in (False,True):
            pose,_,_,_=self.est.process(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),display_flip_y=flipped)
            self.assertEqual(set(pose.tag_ids),{3,4})
            self.assertAlmostEqual(pose.depth_m,.49,delta=.02)

    def test_ruler_reference_applies_to_matching_rear_view_only(self):
        pose=SimpleNamespace(tag_ids=(3,4),yaw_deg=0.,depth_m=.203,tvec=np.zeros((3,1)))
        self.assertAlmostEqual(self.est.reference_correction(pose,(480,640,3)),.0317)
        self.assertEqual(self.est.reference_correction(pose,(240,320,3)),0.)
        for ids,yaw,depth in [((3,),0.,.203),((3,4),30.,.203),((3,4),0.,.5),((0,1),0.,.203)]:
            pose.tag_ids,pose.yaw_deg,pose.depth_m=ids,yaw,depth
            self.assertEqual(self.est.reference_correction(pose,(480,640,3)),0.)

    def setup_route(self):
        geom=Geometry(camera_forward_m=.115,camera_bearing_sign=1)
        self.nav=ConvoyNavigator(geom,Tuning(),LAYOUT)

    def frame(self,t,rear,heading,b,records):
        nav=self.nav
        nav.pose=Pose(b[0],b[1],math.degrees(b[2]))
        nav.odom_time=t
        nav.history.append((t,nav.pose))
        rot=np.array([[math.cos(b[2]), math.sin(b[2])],[-math.sin(b[2]), math.cos(b[2])]])
        x,y=rot@(np.array(rear)-b[:2])
        tag=SimpleNamespace(depth_m=x-.115,tvec=np.array([[y],[0.],[x-.115]]),
            yaw_deg=math.degrees(heading-b[2]),yaw_reliable=True,tag_ids=(3,4))
        pic=SimpleNamespace(observation=SimpleNamespace(captured_at=t),pose=tag)
        return nav.command(t,pic,records,0)

    def test_stationary_leader_closed_loop_and_restart(self):
        self.setup_route()
        b=np.array([0.,.025,.04]);rear=[.95,0.]
        states=set()
        for tick in range(1100):
            gap=(rear[0]-b[0])/math.cos(b[2])-.0951
            diff=.0656*math.tan(-b[2])
            records=[measurement(1000*(gap+.01835+v*diff/2)) for v in (1,-1)]
            wheels=self.frame(10+tick*.04,rear,0,b,records) or (0,0)
            states.add(self.nav.state)
            left,right=np.array(wheels)*.002
            b+=.04*np.array([(left+right)/2*math.cos(b[2]),(left+right)/2*math.sin(b[2]),(left-right)/.14])
        self.assertEqual(self.nav.state,"PARKED",(b,states,self.nav.diagnostics))
        self.assertLess(abs(self.nav.diagnostics["gap_m"]-.10),.02)
        self.assertLess(abs(b[1]),.020)
        self.assertLess(abs(math.degrees(b[2])),3)
        self.assertIsNotNone(self.frame(54.1,[1.25,0],0,b,[measurement(445)]*2))

    def test_obstacle_and_invalid_near_tof_hold(self):
        self.setup_route()
        for tick in range(20):
            result=self.frame(1+tick*.04,[.28,0],0,[0.,0.,0.],[])
        self.assertIsNone(result)
        self.assertEqual(self.nav.state,"WAIT_DUAL_TOF")
        self.assertIsNone(self.frame(1.80,[.28,0],0,[0.,0.,0.],[measurement(70),measurement(190)]))
        self.assertEqual(self.nav.state,"FRONT_BLOCKED")

    def test_web_session_expires_and_uwb_mask(self):
        board=SimpleNamespace()
        session=Session(board)
        token=session.action("start",None,10.)
        session.action("keep",token,10.1)
        with self.assertRaises(ValueError):
            session.action("keep",token,10.4)
        session.action("stop",None,10.5)
        self.assertEqual(board.intent.mode,"Stopped")
        line="AT+RANGE=tid:2,mask:02,seq:7,range:(0,130),ancid:(-1,3)"
        self.assertEqual(parse_uwb({"line":line})["links"],[{"tag":2,"anchor":3,"cm":130}])


    def test_side_view_routes_around_leader_and_tag_loss_stops(self):
        self.setup_route()
        b=np.array([0.,0.,0.])
        # A is facing toward B. Its body blocks a straight path to its rear.
        for i in range(20):
            self.frame(2+i*.04,[.85,.03],math.pi,b,[measurement(750)]*2)
        self.assertEqual(self.nav.state,"ROUTE_AROUND")
        self.assertGreater(abs(self.nav.diagnostics["waypoint_m"][1]),.10)
        lost=SimpleNamespace(observation=SimpleNamespace(captured_at=2.8),pose=None)
        self.assertIsNone(self.nav.command(2.8,lost,[],0))
        self.assertEqual(self.nav.state,"WAIT_TAG")

    def test_powered_leader_cannot_enter_final_docking(self):
        self.setup_route()
        self.nav.leader_moving=lambda now: True
        for i in range(20):
            self.frame(2+i*.04,[.8,0],0,[0.,0.,0.],[])
        self.assertFalse(self.nav.diagnostics["stationary"])
        self.assertEqual(self.nav.state,"FOLLOW")

    def test_close_cropped_tags_handoff_and_stop(self):
        self.setup_route()
        for i in range(16):
            self.frame(2+i*.04,[.31145,0.],0.,[0.,0.,0.],[measurement(226)]*2)
        def cropped(t, travel, ranges):
            self.nav.pose=Pose(travel,0.,0.)
            self.nav.odom_time=t
            return self.nav.command(t,SimpleNamespace(observation=SimpleNamespace(captured_at=t),pose=None),ranges,0.)
        self.assertIsNone(cropped(2.8,.027,[]))
        self.assertEqual(cropped(2.9,.027,[measurement(199)]*2),(30,30))
        self.assertEqual(self.nav.state,"TOF_DOCK")
        self.assertIsNone(cropped(3.6,.100,[measurement(126)]*2))
        self.assertIsNone(cropped(4.7,.100,[measurement(126)]*2))
        self.assertEqual(self.nav.state,"PARKED")
        self.assertIsNone(cropped(4.8,.1,[measurement(90),measurement(180)]))
        self.assertEqual(self.nav.state,"CHECK_REAR_SURFACE")
        self.assertIsNone(cropped(4.9,.095,[measurement(130)]*2))
        self.assertEqual(self.nav.state,"WAIT_TAG")

    def test_jitter_stops_wheels_but_keeps_contiguous_stationary_exposures(self):
        self.setup_route()
        pair=[measurement(276)]*2
        tag=SimpleNamespace(depth_m=.24645,tvec=np.array([[0.],[0.],[.24645]]),
                            tag_ids=(3,4),yaw_deg=0.,yaw_reliable=True)
        self.nav.history.append((1.9,self.nav.pose))
        for stamp in [2.,2.20,2.40,2.60]:
            self.nav.history.append((stamp,self.nav.pose))
            self.nav.odom_time=stamp+.25
            picture=SimpleNamespace(observation=SimpleNamespace(captured_at=stamp),pose=tag)
            self.nav.command(stamp+.25,picture,pair,0.)
            if stamp<2.60:
                self.assertIsNone(self.nav.command(stamp+.36,picture,pair,0.))
        self.assertTrue(self.nav.diagnostics["stationary"])
        self.frame(3.1,[.36145,0.],0.,[0.,0.,0.],pair)
        self.assertEqual(self.nav.state,"ACQUIRING")

    def test_cropped_close_view_cannot_start_or_resume_after_stop(self):
        self.setup_route()
        pix=SimpleNamespace(observation=SimpleNamespace(captured_at=2.7),pose=None)
        pair=[measurement(199)]*2
        self.nav.odom_time=2.7
        self.assertIsNone(self.nav.command(2.7,pix,pair,0.))
        for i in range(16):
            self.frame(3+i*.04,[.31145,0.],0.,[0.,0.,0.],[measurement(226)]*2)
        self.assertIsNotNone(self.nav.dock_reference)
        self.nav.pause(3.62)
        pix.observation.captured_at=self.nav.odom_time=3.7
        self.assertIsNone(self.nav.command(3.7,pix,pair,0.))

    def test_confirmed_rear_keeps_its_budget_across_single_tag_and_missing_video(self):
        self.setup_route()
        for i in range(16):
            self.frame(2+i*.04,[.31145,0.],0.,[0.,0.,0.],[measurement(226)]*2)
        ref=self.nav.dock_reference
        tag=SimpleNamespace(tag_ids=(3,),depth_m=.19645,tvec=np.zeros((3,1)),yaw_deg=24.)
        pic=SimpleNamespace(observation=SimpleNamespace(captured_at=2.64),pose=tag)
        self.nav.odom_time=2.64
        pair=[measurement(226)]*2
        self.assertEqual(self.nav.command(2.64,pic,pair,0.),(30,30))
        self.assertIs(self.nav.dock_reference,ref)
        self.nav.odom_time=3.4
        self.nav.pose=Pose(.026,0.,0.)
        self.assertEqual(self.nav.command(3.4,None,[measurement(200)]*2,0.),(30,30))
        self.assertAlmostEqual(self.nav.diagnostics["remaining_forward_m"],.074,delta=.001)
        self.nav.pose=Pose(.101,0.,0.)
        self.assertIsNone(self.nav.command(3.4,None,[measurement(137)]*2,0.))
        self.assertEqual(self.nav.state,"DOCK_TRAVEL_LIMIT")
        self.assertIsNone(self.nav.dock_reference)

    def test_single_rear_tag_disagrees_with_confirmed_position(self):
        self.setup_route()
        for i in range(16):
            self.frame(2+i*.04,[.31145,0.],0.,[0.,0.,0.],[measurement(226)]*2)
        tag=SimpleNamespace(tag_ids=(4,),depth_m=.32,tvec=np.zeros((3,1)))
        pic=SimpleNamespace(observation=SimpleNamespace(captured_at=2.64),pose=tag)
        self.nav.odom_time=2.64
        self.assertIsNone(self.nav.command(2.64,pic,[measurement(226)]*2,0.))
        self.assertIsNone(self.nav.dock_reference)

    def test_measured_rear_surface_yields_ruler_gap(self):
        for gap, pair in ((.10, (124,127)), (.20,(226,228))):
            self.setup_route()
            rear = [gap+.0951+.01635,0.]
            for i in range(20):
                self.frame(2+i*.04,rear,0.,[0.,0.,0.],[measurement(v) for v in pair])
            self.assertTrue(self.nav.diagnostics["tof_matched"])
            self.assertAlmostEqual(self.nav.diagnostics["gap_m"],gap,delta=.002)

    def test_moderate_ambient_requires_corroboration(self):
        for obstacle,both_dim,expired,expected in [(False,False,False,True),
                (True,False,False,False),(False,True,False,False),(False,False,True,False)]:
            self.setup_route()
            left = measurement(224 if not obstacle else 105)
            left.update(signal_kcps=9744,ambient_kcps=344,sigma_mm=1.25)
            right = measurement(228)
            right.update(signal_kcps=9360,ambient_kcps=544,sigma_mm=1.25)
            if both_dim:
                left.update(signal_kcps=9300,ambient_kcps=540)
            if expired:
                right["age_ms"]=350
            for i in range(20):
                self.frame(2+i*.04,[.31,0.],0.,[0.,0.,0.],[left,right])
            self.assertEqual(self.nav.diagnostics["tof_matched"],expected)
            self.assertEqual(self.nav.diagnostics["tof_pair_check"],expected)
            if obstacle:
                self.assertEqual(self.nav.state,"FRONT_BLOCKED")

    def test_short_tag_loss_uses_world_waypoint_then_refreshes_or_expires(self):
        self.setup_route()
        clear = [measurement(660)] * 2
        def lost(now, x):
            self.nav.odom_time = now
            self.nav.pose = Pose(x, 0., 0.)
            return self.nav.command(now, SimpleNamespace(
                observation=SimpleNamespace(captured_at=now), pose=None), clear, 0.)
        self.assertIsNone(lost(1.9, 0.))
        for i in range(20):
            self.frame(2+i*.04,[.8,0.],0,[0.,0.,0.],clear)
        original = self.nav.target_xy
        self.assertIsNotNone(lost(2.83,.02))
        self.assertEqual(self.nav.state,"TRACK_LAST_WAYPOINT")
        self.assertAlmostEqual(self.nav.diagnostics["waypoint_m"][0], original[0]-.02)
        self.frame(2.90,[.95,0.],0,[.02,0.,0.],clear)
        self.assertNotEqual(self.nav.target_xy,original)
        self.assertIsNotNone(lost(3.1,.03))
        self.assertIsNone(lost(3.66,.03))
        self.assertIsNone(self.nav.target_xy)

    def test_remembered_waypoint_guards_cancel_it(self):
        clear = [measurement(660)] * 2
        for case in ("too far","close echo","stale video","stale encoders","close docking","pause"):
            with self.subTest(case=case):
                self.setup_route()
                for i in range(20):
                    self.frame(2+i*.04,[.28 if case=="close docking" else .8,0.],0,[0.,0.,0.],clear)
                self.nav.pose = Pose(.07 if case=="too far" else 0.,0.,0.)
                self.nav.odom_time = 2.3 if case=="stale encoders" else 2.82
                if case=="pause":
                    self.nav.pause(2.80)
                pic = SimpleNamespace(observation=SimpleNamespace(
                    captured_at=2.4 if case=="stale video" else 2.82),pose=None)
                self.assertIsNone(self.nav.command(2.82,pic,
                    [measurement(120)]*2 if case=="close echo" else clear,0.))
                self.assertIsNone(self.nav.target_xy)

    def test_real_station_uses_new_route_and_stops_on_lost_tag(self):
        from test_station_integration import StationRun
        def scenario(run):
            run.set_intent(mode="Auto")
            run.set_fresh_tag()
            run.camera.picture.pose=(SimpleNamespace(depth_m=.7,tvec=np.array([[0.],[0.],[.7]]),
                tag_ids=(3,4),yaw_deg=0.,yaw_reliable=True) if run.elapsed<2 else None)
        run=StationRun(scenario,duration=3.)
        self.setup_route()
        run.station.route=run.station.nav=self.nav
        records=run.run()
        self.assertTrue(any(t<2 and (l or r) for t,l,r in run.board.applied))
        self.assertTrue(any(t>=2 and path=="/stop" for t,path,_ in records))
        self.assertTrue(any(2.1<t<2.75 and (l or r) for t,l,r in run.board.applied))
        self.assertFalse(any(t>2.75 and (l or r) for t,l,r in run.board.applied))

    def test_leader_web_controls_forward_only_to_leader(self):
        from http.server import ThreadingHTTPServer
        from threading import Thread
        from unittest.mock import patch
        from urllib.request import Request, urlopen
        from convoy_web import handler, leader_controls
        for version in (True,False):
            page=leader_controls(version).decode()
            self.assertIn('fetch("/leader"+path',page)
            self.assertIn("/leader/status",page)
        camera=SimpleNamespace(picture=None)
        with ThreadingHTTPServer(("127.0.0.1",0),handler(camera,None,[],None,"leader")) as server:
            origin="http://127.0.0.1:"+str(server.server_port)
            thread=Thread(target=server.handle_request);thread.start()
            with patch("convoy_web.request",return_value="OK") as call:
                req=Request(origin+"/leader/drive",data=b"token=abcdef01&x=0&y=20",
                    headers={"Origin":origin,"X-Car-Control":"1"})
                self.assertEqual(urlopen(req,timeout=2).read(),b"OK")
                call.assert_called_once_with("leader","/drive",fields={"token":"abcdef01","x":"0","y":"20"})
            thread.join(2)

    def test_moving_arc_then_stop_with_actual_wheel_limiter(self):
        from motor_output import MotorOutput
        self.setup_route()
        limiter=MotorOutput()
        b=np.array([0.,-.055,-.025])
        rear=np.array([.64,0.])
        yaw_a=0.
        states=set()
        geometry=self.nav.geometry
        geom=self.nav.layout
        # The synthetic front sensors raycast the finite flat rear surface.
        for tick in range(1500):
            now=2+tick*.04
            moving=tick<200
            self.nav.leader_moving=lambda when: moving
            if moving:
                yaw_a+=.04*.09
                rear+=.04*.062*np.array([math.cos(yaw_a),math.sin(yaw_a)])
            heading=b[2]
            d=np.array([math.cos(heading),math.sin(heading)])
            side=np.array([-d[1],d[0]])
            axis=np.array([math.cos(yaw_a),math.sin(yaw_a)])
            lateral=np.array([-axis[1],axis[0]])
            reads=[]
            for position in (-1,1):
                sensor=b[:2]+d*(geom['axle_to_front_bumper_mm']-geom['tof_behind_bumper_mm'])/1000+side*position*.0328
                surface=rear+axis*(geom["rear_tof_surface_inset_mm"]-geom["rear_tag_to_rear_bumper_mm"])/1000
                distance=((surface-sensor)@axis)/(d@axis)
                hit=sensor+distance*d
                reads.append(measurement(distance*1000) if distance>0 and abs((hit-rear)@lateral)<.112 else None)
            result=self.frame(now,rear,yaw_a,b,reads)
            if result is None:
                limiter.reset()
                wheels=(0,0)
            else:
                wheels=limiter.next(result,now)
                limiter.acknowledge(now)
            states.add(self.nav.state)
            left,right=np.array(wheels)*.002
            speed,omega=(left+right)/2,(left-right)/geometry.track_width_m
            b+=.04*np.array([speed*d[0],speed*d[1],omega])
            self.nav.speed=speed
            self.nav.yaw_rate=omega
        self.assertIn("FOLLOW",states)
        self.assertEqual(self.nav.state,"PARKED",(b,states,self.nav.diagnostics))
        self.assertLess(abs(self.nav.diagnostics["gap_m"]-.10),.025)
        self.assertLess(abs(self.nav.diagnostics["heading_deg"]),5)
