import React, { useEffect, useRef } from 'react';
import {
  motion,
  useMotionValue,
  useSpring,
  useReducedMotion,
} from 'framer-motion';

const CENTER = 7;
const COLLAPSED = {
  x1: CENTER,
  y1: CENTER,
  x2: CENTER,
  y2: CENTER,
  opacity: 0,
};

/** Three-line icon set for landing interactions */
export const MORPH_ICONS = {
  arrow: {
    lines: [
      { x1: 2, y1: 7, x2: 12, y2: 7 },
      { x1: 7.5, y1: 2.5, x2: 12, y2: 7 },
      { x1: 7.5, y1: 11.5, x2: 12, y2: 7 },
    ],
    rotation: 0,
    group: 'arrow',
  },
  check: {
    lines: [
      { x1: 2, y1: 7.5, x2: 5.5, y2: 11 },
      { x1: 5.5, y1: 11, x2: 12, y2: 3 },
      COLLAPSED,
    ],
    rotation: 0,
  },
  shield: {
    lines: [
      { x1: 7, y1: 1.5, x2: 12, y2: 4 },
      { x1: 12, y1: 4, x2: 12, y2: 8.5 },
      { x1: 12, y1: 8.5, x2: 7, y2: 12.5 },
    ],
    rotation: 0,
  },
  chart: {
    lines: [
      { x1: 3, y1: 11, x2: 3, y2: 7 },
      { x1: 7, y1: 11, x2: 7, y2: 4 },
      { x1: 11, y1: 11, x2: 11, y2: 2 },
    ],
    rotation: 0,
  },
  users: {
    lines: [
      { x1: 4, y1: 10, x2: 4, y2: 6.5 },
      { x1: 7, y1: 11, x2: 7, y2: 5 },
      { x1: 10, y1: 10, x2: 10, y2: 6.5 },
    ],
    rotation: 0,
  },
  cloud: {
    lines: [
      { x1: 2.5, y1: 8.5, x2: 11.5, y2: 8.5 },
      { x1: 4, y1: 8.5, x2: 4, y2: 5.5 },
      { x1: 10, y1: 8.5, x2: 10, y2: 6 },
    ],
    rotation: 0,
  },
};

const springLine = { type: 'spring', stiffness: 380, damping: 28, mass: 0.6 };
const springRot = { type: 'spring', stiffness: 260, damping: 24 };

function MorphingIcon({
  name = 'arrow',
  size = 18,
  strokeWidth = 1.75,
  color = 'currentColor',
  className = '',
}) {
  const reduced = useReducedMotion() ?? false;
  const definition = MORPH_ICONS[name] || MORPH_ICONS.arrow;
  const prevGroup = useRef(definition.group);
  const rotation = useMotionValue(definition.rotation ?? 0);
  const rotationSpring = useSpring(
    rotation,
    reduced ? { stiffness: 1200, damping: 80 } : springRot,
  );

  useEffect(() => {
    const next = definition.rotation ?? 0;
    const sameGroup =
      definition.group && prevGroup.current && definition.group === prevGroup.current;
    if (sameGroup && !reduced) {
      rotation.set(next);
    } else if (typeof rotation.jump === 'function') {
      rotation.jump(next);
    } else {
      rotation.set(next);
    }
    prevGroup.current = definition.group;
  }, [definition, reduced, rotation]);

  const lineTransition = reduced ? { duration: 0 } : springLine;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 14 14"
      fill="none"
      aria-hidden="true"
      className={className}
      style={{ display: 'block', overflow: 'visible' }}
    >
      <motion.g style={{ rotate: rotationSpring, transformOrigin: '7px 7px' }}>
        {definition.lines.map((line, i) => (
          <motion.line
            key={i}
            x1={line.x1}
            y1={line.y1}
            x2={line.x2}
            y2={line.y2}
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            initial={false}
            animate={{
              x1: line.x1,
              y1: line.y1,
              x2: line.x2,
              y2: line.y2,
              opacity: line.opacity ?? 1,
            }}
            transition={lineTransition}
          />
        ))}
      </motion.g>
    </svg>
  );
}

export default MorphingIcon;
