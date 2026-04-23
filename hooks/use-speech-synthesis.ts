"use client";

import { useEffect, useMemo, useRef, useState } from "react";

export function useSpeechSynthesis() {
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [speaking, setSpeaking] = useState(false);
  const [supported, setSupported] = useState(false);
  const startedAtRef = useRef<number | null>(null);

  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setSupported(false);
      return;
    }
    setSupported(true);
    const loadVoices = () => setVoices(window.speechSynthesis.getVoices());
    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
    return () => {
      window.speechSynthesis.onvoiceschanged = null;
    };
  }, []);

  const defaultVoice = useMemo(() => voices.find((voice) => voice.default) ?? voices[0], [voices]);

  function speak(
    text: string,
    voiceName: string,
    handlers?: { onStart?: (latencyMs: number) => void; onEnd?: () => void }
  ) {
    if (!supported || !text.trim()) {
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    const voice = voices.find((item) => item.name === voiceName) ?? defaultVoice;
    if (voice) {
      utterance.voice = voice;
    }
    startedAtRef.current = performance.now();
    utterance.onstart = () => {
      setSpeaking(true);
      handlers?.onStart?.((performance.now() - (startedAtRef.current ?? performance.now())) | 0);
    };
    utterance.onend = () => {
      setSpeaking(false);
      handlers?.onEnd?.();
    };
    utterance.onerror = () => {
      setSpeaking(false);
      handlers?.onEnd?.();
    };
    window.speechSynthesis.speak(utterance);
  }

  function cancel() {
    window.speechSynthesis.cancel();
    setSpeaking(false);
  }

  return {
    supported,
    voices,
    speaking,
    speak,
    cancel
  };
}
