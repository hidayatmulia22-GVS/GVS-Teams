import React from "react";
import { Composition } from "remotion";
import { GvsVideo } from "./GvsVideo";
import renderData from "../public/render_data.json";

export const RemotionRoot: React.FC = () => {
  const fps = 60;
  const totalFrames = Math.max(120, Math.ceil((renderData.totalDuration || 10) * fps));
  return (
    <Composition
      id="GvsVideo"
      component={GvsVideo}
      durationInFrames={totalFrames}
      fps={fps}
      width={1080}
      height={1920}
    />
  );
};
