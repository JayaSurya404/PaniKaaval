// Hand-drawn Nilgiri ridgelines and rows of tea, with reusable foreground trees.
export default function Mountain() {
  return (
    <svg
      className="mountain"
      aria-hidden="true"
      viewBox="0 0 900 220"
      preserveAspectRatio="xMaxYMax slice"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#b8e2f8" />
          <stop offset=".69" stopColor="#f4f9e8" />
        </linearGradient>
        <linearGradient id="fog">
          <stop stopColor="#e5f4ff" />
          <stop offset="1" stopColor="#e5f4ff" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="front" x2="1" y2=".3">
          <stop stopColor="#5ea7ba" />
          <stop offset="1" stopColor="#1e6485" />
        </linearGradient>
        <path
          id="pine"
          d="M0 0 -5 15 -2 14 -9 25 -5 23 -13 37 -7 34 -17 49 -2 46 -2 56 2 56 2 46 16 49 7 34 12 37 5 23 8 25 2 14 5 15Z"
        />
        <path
          id="bird"
          d="M0 0 Q7 -1 11 6 Q15 0 23 1 Q16 2 11 9 Q6 2 0 0"
          fill="#5686a1"
        />
      </defs>
      <rect width="900" height="220" fill="url(#sky)" />
      <circle cx="620" cy="94" r="61" fill="#fffcdf" opacity=".28" />
      <circle cx="620" cy="94" r="46" fill="#fff8d9" />
      <g fill="#fff" opacity=".64">
        <path d="M307 77q13-10 30-9 26-32 61-3 12-3 25 5l32 7Z" />
        <path d="M663 51q16-7 33-7 26-19 46-4 25-1 38 11Z" />
        <path d="M497 95q50-12 80-4l65 4Z" />
      </g>
      <use href="#bird" transform="translate(493 49) scale(.8)" />
      <use href="#bird" transform="translate(532 37) scale(.52)" />
      <use href="#bird" transform="translate(517 65) scale(.47)" />
      <path
        fill="#b3d9e7"
        d="M0 143 224 105 286 114 397 86 449 97 482 89 534 103 564 99 628 119 729 88 900 115V220H0"
      />
      <path
        fill="#8bc1d7"
        d="M0 158Q180 87 237 115L316 123Q392 107 435 119L499 133Q563 140 606 124L725 95 795 71 901 97V220H0"
      />
      <path
        fill="#72b0ca"
        d="M900 91Q833 71 777 105T641 138Q560 157 473 154L0 122V220H900Z"
      />
      <path
        fill="#589db9"
        d="M0 155Q133 124 256 123T484 147Q562 170 758 160L900 220H0Z"
      />
      <path
        fill="#d9eef4"
        opacity=".53"
        d="M295 178Q385 144 553 164T816 135L708 208Z"
      />
      <path fill="#3e89a3" d="M575 220Q648 156 731 145T900 115V220Z" />
      {Array.from({ length: 38 }, (_, i) => (
        <use
          key={i}
          href="#pine"
          fill="#3e89a3"
          transform={`translate(${670 + i * 6.5} ${141 - i * 0.92 + Math.cos(i) * 3}) scale(${0.33 + 0.12 * Math.cos(i * 2)})`}
        />
      ))}
      <path
        fill="url(#front)"
        d="M0 160Q170 180 321 162T610 199Q683 226 754 220H0Z"
      />
      <g fill="none" stroke="#9bd0d9" strokeWidth="3" opacity=".7">
        {Array.from({ length: 8 }, (_, i) => (
          <path
            key={i}
            d={`M${218 + i * 37} 224 q30 -${78 - i * 7} ${168 + i * 6} -${62 - i * 6}`}
          />
        ))}
      </g>
      <g transform="translate(531 166)">
        <path fill="#f8f2d9" d="M0 3h38v16H0z" />
        <path fill="#b2d2d9" d="M27 3l7-7 8 7v16H27Z" />
        <path
          fill="#285571"
          d="M-4 4 5-6H35L26 4ZM32-6H36L46 5H42ZM16 9h6v10h-6zM4 8h6v6H4zM31 8h6v6h-6z"
        />
      </g>
      <path fill="#215e7c" d="M649 220Q760 172 900 159V220Z" />
      {[746, 781, 804, 837, 862, 892, 484, 467].map((x, i) => (
        <use
          key={i}
          href="#pine"
          fill={i < 6 ? "#205c79" : "#337d95"}
          transform={`translate(${x} ${[148, 117, 127, 91, 114, 64, 135, 150][i]}) scale(${[0.95, 1.3, 1, 1.6, 1.3, 2.1, 0.8, 0.6][i]})`}
        />
      ))}
      <rect width="444" height="220" fill="url(#fog)" />
    </svg>
  );
}
