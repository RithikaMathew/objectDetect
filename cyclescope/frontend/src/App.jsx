import { useEffect, useLayoutEffect, useState } from "react";
import FolderSetup from "./FolderSetup";
import Home from "./Home";
import LocationResults from "./LocationResults";
import Job from "./Job";
import CyclistClips from "./CyclistClips";
import TimingLineFrames from "./TimingLineFrames";
import GateReview from "./GateReview";
import StudyGuide from "./StudyGuide";
import FacilityReview from "./FacilityReview";
import TimingStudy from "./TimingStudy";
import PleasantTiming from "./PleasantTiming";



export default function App() {
  const [hash, setHash] = useState(() => location.hash);
  const id = hash.startsWith("#/job/") ? hash.slice(6) : null;
  const resultsLocation = hash.startsWith("#/location-results/") ? decodeURIComponent(hash.slice(19)) : null;
  const setup = hash.match(/^#\/location-setup\/(lines|segments)\/(.+)$/);
  const section = hash === "#analyze" ? "analyze" : hash === "#library" ? "library" : "overview";
  const scrollToSection = () => {
    if (resultsLocation || setup) { window.scrollTo(0,0); return; }
    if (id || ['#/pleasant-timing','#/cyclist-clips','#/timing-line-frames','#/gate-review','#/facility-review','#/timing-study'].includes(hash)) return;
    if (section === "overview") window.scrollTo(0, 0);
    else document.getElementById(section)?.scrollIntoView({block: "start"});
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
        <span className="tag">Traffic safety research</span><nav className="header-nav" aria-label="Main navigation" onClick={e => { if (e.target.closest("a")?.getAttribute("href") === location.hash) scrollToSection(); }}><a href="#/" aria-current={!id && section === "overview" ? "location" : undefined}>Overview</a><a href="#analyze" aria-current={!id && section === "analyze" ? "location" : undefined}>Analyze</a><a href="#library" aria-current={!id && section === "library" ? "location" : undefined}>Video library</a></nav><span className="local-badge">Local workspace</span>
      </header>
      <main>{setup ? <FolderSetup key={hash} tool={setup[1]} location={decodeURIComponent(setup[2])}/> : resultsLocation ? <LocationResults key={resultsLocation} location={resultsLocation}/> : hash === "#/pleasant-timing" ? <PleasantTiming/> : hash === "#/facility-review" ? <FacilityReview/> : hash === "#/timing-study" ? <TimingStudy/> : hash === "#/gate-review" ? <GateReview/> : hash === "#/timing-line-frames" ? <TimingLineFrames/> : hash === "#/cyclist-clips" ? <CyclistClips/> : id ? <Job key={id} id={id} /> : <Home />}</main>
      <StudyGuide jobId={id}/>
    </div>
  );
}
