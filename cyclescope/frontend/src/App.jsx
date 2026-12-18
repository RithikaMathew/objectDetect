import { useEffect, useLayoutEffect, useState } from "react";
import FolderSetup from "./FolderSetup";
import Home from "./Home";
import LocationResults from "./LocationResults";
import Job from "./Job";
import BlindSpeedReview from "./BlindSpeedReview";
import CyclistClips from "./CyclistClips";
import TimingLineFrames from "./TimingLineFrames";
import GateReview from "./GateReview";
import StudyGuide from "./StudyGuide";
import Guide from "./Guide";
import FacilityReview from "./FacilityReview";
import TimingStudy from "./TimingStudy";
import PleasantTiming from "./PleasantTiming";



export default function App() {
  const [storage,setStorage]=useState('Checking library…');
  useEffect(()=>{
    fetch('/api/config').then(r=>{if(!r.ok)throw Error();return r.json()})
      .then(c=>setStorage(c.shared_storage?'Shared · Orange':'Local workspace'))
      .catch(()=>setStorage('Library unavailable'));
  },[]);
  const [hash, setHash] = useState(() => location.hash);
  const [jobPath,jobQuery]=hash.startsWith("#/job/")?hash.slice(6).split("?",2):[];
  const id=jobPath||null;
  const riderValue=new URLSearchParams(jobQuery).get('rider');
  const riderId=riderValue&&/^\d+$/.test(riderValue)?Number(riderValue):null;
  const blindSpeed=id&&riderId!=null&&new URLSearchParams(jobQuery).get('blind')==='1';
  const resultsLocation = hash.startsWith("#/location-results/") ? decodeURIComponent(hash.slice(19)) : null;
  const setup = hash.match(/^#\/location-setup\/(lines|segments|homography)\/(.+)$/);
  const section = hash === "#analyze" || hash === "#/analyze" ? "analyze" : hash === "#library" || hash === "#/library" ? "library" : hash === "#/guide" ? "guide" : "overview";
  const scrollToSection = () => {
    if (resultsLocation || setup || riderId!=null) { window.scrollTo(0,0); return; }
    if (id || ['#/pleasant-timing','#/cyclist-clips','#/timing-line-frames','#/gate-review','#/facility-review','#/timing-study'].includes(hash)) return;
    window.scrollTo(0, 0);
  };
  useLayoutEffect(scrollToSection, [hash]);
  useEffect(() => {
    const h = () => setHash(location.hash);
    addEventListener("hashchange", h);
    return () => removeEventListener("hashchange", h);
  }, []);
  return (
    <div className="app">
      <header className="top">
        <a href="#/" className="brand"><span className="brand-mark" aria-hidden="true">◎</span>CycleScope</a>
        <span className="tag">Traffic safety research</span><nav className="header-nav" aria-label="Main navigation"><a href="#/" aria-current={!id && section === "overview" ? "page" : undefined}>Overview</a><a href="#/analyze" aria-current={!id && section === "analyze" ? "page" : undefined}>Analyze</a><a href="#/library" aria-current={!id && section === "library" ? "page" : undefined}>Video library</a><a href="#/guide" aria-current={!id && section === "guide" ? "page" : undefined}>How it works</a></nav><span className="local-badge">{storage}</span>
      </header>
      <main>{setup ? <FolderSetup key={hash} tool={setup[1]} location={decodeURIComponent(setup[2])}/> : resultsLocation ? <LocationResults key={resultsLocation} location={resultsLocation}/> : hash === "#/pleasant-timing" ? <PleasantTiming/> : hash === "#/facility-review" ? <FacilityReview/> : hash === "#/timing-study" ? <TimingStudy/> : hash === "#/gate-review" ? <GateReview/> : hash === "#/timing-line-frames" ? <TimingLineFrames/> : hash === "#/cyclist-clips" ? <CyclistClips/> : blindSpeed ? <BlindSpeedReview key={hash} id={id} riderId={riderId}/> : id ? <Job key={id} id={id} riderId={riderId}/> : section === "guide" ? <Guide/> : <Home page={section}/>}</main>
      {id&&!blindSpeed&&<StudyGuide jobId={id}/>}
    </div>
  );
}
