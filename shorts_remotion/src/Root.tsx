import { Composition } from "remotion";
import { ShortVideo } from "./ShortVideo";

import s01_semantic from "../public/data/s01-semantic.json";
import s02_semantic from "../public/data/s02-semantic.json";
import s03_semantic from "../public/data/s03-semantic.json";
import s04_semantic from "../public/data/s04-semantic.json";
import s05_semantic from "../public/data/s05-semantic.json";

const clips = [s01_semantic, s02_semantic, s03_semantic, s04_semantic, s05_semantic];

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {clips.map((clip) => (
        <Composition
          key={clip.id}
          id={clip.id}
          component={ShortVideo}
          durationInFrames={Math.ceil(clip.duration * 30)}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={clip}
        />
      ))}
    </>
  );
};
