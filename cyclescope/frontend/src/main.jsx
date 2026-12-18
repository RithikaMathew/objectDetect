import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

import SaveStatus,{watchSaves} from './SaveStatus';
watchSaves();
createRoot(document.getElementById("root")).render(<><App /><SaveStatus /></>);
