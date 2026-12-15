"use client";
import { useEffect } from "react";
import { watchUser } from "@/lib/auth";

export default function Home() {
  useEffect(() => {
    let stop = () => {};
    watchUser((u) => window.location.replace(u ? "/dashboard/" : "/signin/")).then((s) => (stop = s));
    return () => stop();
  }, []);
  return <div className="center">Loading SmartFit…</div>;
}
