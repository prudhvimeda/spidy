"use client";

import { useCallback, useEffect, useRef, useState } from "react";

type RecognitionEvent = {
  results: SpeechRecognitionResultList;
};

type RecognitionErrorEvent = {
  error: string;
};

interface BrowserSpeechRecognition {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: ((event: RecognitionEvent) => void) | null;
  onerror: ((event: RecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
}

declare global {
  interface Window {
    webkitSpeechRecognition?: new () => BrowserSpeechRecognition;
    SpeechRecognition?: new () => BrowserSpeechRecognition;
  }
}

export function useSpeechRecognition() {
  const recognitionRef = useRef<BrowserSpeechRecognition | null>(null);
  const [supported, setSupported] = useState(false);
  const [listening, setListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState("");
  const [error, setError] = useState<string | null>(null);
  const finalTranscriptRef = useRef("");
  const interimTranscriptRef = useRef("");
  const onFinalRef = useRef<((value: string) => void) | null>(null);

  useEffect(() => {
    const Recognition = window.SpeechRecognition ?? window.webkitSpeechRecognition;
    if (!Recognition) {
      setSupported(false);
      return;
    }
    setSupported(true);
    recognitionRef.current = new Recognition();
    recognitionRef.current.continuous = true;
    recognitionRef.current.interimResults = true;
    recognitionRef.current.lang = "en-US";
    recognitionRef.current.onresult = (event) => {
      let interim = "";
      let finalTranscript = finalTranscriptRef.current;

      for (let i = 0; i < event.results.length; i += 1) {
        const result = event.results[i];
        const text = result[0]?.transcript ?? "";
        if (result.isFinal) {
          finalTranscript += text;
        } else {
          interim += text;
        }
      }

      finalTranscriptRef.current = finalTranscript;
      interimTranscriptRef.current = interim;
      setInterimTranscript(interim);
    };
    recognitionRef.current.onerror = (event) => {
      setError(event.error);
      setListening(false);
    };
    recognitionRef.current.onend = () => {
      setListening(false);
      const transcript = `${finalTranscriptRef.current} ${interimTranscriptRef.current}`.trim();
      if (transcript) {
        onFinalRef.current?.(transcript);
      }
      finalTranscriptRef.current = "";
      interimTranscriptRef.current = "";
      setInterimTranscript("");
    };
  }, []);

  const start = useCallback((onFinal: (value: string) => void) => {
    if (!recognitionRef.current) {
      setError("Speech recognition is not available in this browser.");
      return;
    }
    onFinalRef.current = onFinal;
    finalTranscriptRef.current = "";
    interimTranscriptRef.current = "";
    setInterimTranscript("");
    setError(null);
    setListening(true);
    recognitionRef.current.start();
  }, []);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
  }, []);

  const abort = useCallback(() => {
    recognitionRef.current?.abort();
    setListening(false);
    finalTranscriptRef.current = "";
    interimTranscriptRef.current = "";
  }, []);

  return {
    supported,
    listening,
    interimTranscript,
    error,
    start,
    stop,
    abort
  };
}
