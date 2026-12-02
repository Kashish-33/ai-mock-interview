import { useState } from "react";
import InterviewReady from "./components/InterviewReady";
import InterviewSetup from "./components/InterviewSetup";
import SpeechLabScreen from "./components/SpeechLabScreen";
import {
  initialInterviewConfiguration,
  type InterviewConfiguration,
} from "./interview";

type AppScreen = "setup" | "ready" | "speech-lab";

export default function App() {
  const [screen, setScreen] = useState<AppScreen>("setup");
  const [configuration, setConfiguration] = useState<InterviewConfiguration>(
    initialInterviewConfiguration,
  );

  function startInterview(nextConfiguration: InterviewConfiguration) {
    setConfiguration(nextConfiguration);
    setScreen("ready");
  }

  if (screen === "speech-lab") {
    return <SpeechLabScreen onBack={() => setScreen("ready")} />;
  }

  if (screen === "ready") {
    return (
      <InterviewReady
        configuration={configuration}
        onEdit={() => setScreen("setup")}
        onOpenSpeechLab={() => setScreen("speech-lab")}
      />
    );
  }

  return (
    <InterviewSetup
      configuration={configuration}
      onConfigurationChange={setConfiguration}
      onStart={startInterview}
    />
  );
}
