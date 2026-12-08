import { createAvatarSvg } from '../data/avatar.js';

export default function Avatar({ avatar, studentId, className = '' }) {
  return (
    <div
      className={className}
      aria-label={`Avatar personalizado de ${studentId || 'estudante'}`}
      dangerouslySetInnerHTML={{ __html: createAvatarSvg(avatar) }}
    />
  );
}
