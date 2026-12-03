import { createAvatarSvg } from '../data/avatar.js';

export default function Avatar({ avatar, className = '' }) {
  return (
    <div
      className={className}
      aria-label="Avatar personalizado de Carlos Silva"
      dangerouslySetInnerHTML={{ __html: createAvatarSvg(avatar) }}
    />
  );
}
