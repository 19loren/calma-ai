export const avatarCatalog = {
  fundo: {
    label: 'Fundo',
    itens: [
      { id: 'fundo_biblioteca', val: 'biblioteca', nome: 'Biblioteca Calma', preco: 0 },
      { id: 'fundo_entardecer', val: 'entardecer', nome: 'Entardecer Quente', preco: 0 },
      { id: 'fundo_noite', val: 'noite', nome: 'Céu Estrelado', preco: 15 },
      { id: 'fundo_oficina', val: 'oficina', nome: 'Oficina & Projeto', preco: 20 },
    ],
  },
  acessorio: {
    label: 'Acessórios',
    itens: [
      { id: 'acessorio_cafe', val: 'cafe', nome: 'Caneca de Café', preco: 0 },
      { id: 'acessorio_caderno', val: 'caderno', nome: 'Caderno & Caneta', preco: 0 },
      { id: 'acessorio_fone', val: 'fone', nome: 'Fone de Ouvido', preco: 15 },
    ],
  },
  roupa: {
    label: 'Roupas',
    itens: [
      { id: 'roupa_camisa_teal', val: 'camisa_teal', nome: 'Camisa Verde-Água', preco: 0 },
      { id: 'roupa_jaqueta_azul', val: 'jaqueta_azul', nome: 'Jaqueta Azul', preco: 0 },
      { id: 'roupa_jaleco', val: 'jaleco', nome: 'Jaleco Profissional', preco: 20 },
    ],
  },
  oculos: {
    label: 'Óculos',
    itens: [
      { id: 'oculos_leitura', val: 'leitura', nome: 'Óculos de Leitura', preco: 0 },
      { id: 'oculos_nenhum', val: 'nenhum', nome: 'Sem Óculos', preco: 0 },
    ],
  },
  cabelo: {
    label: 'Cabelo',
    itens: [
      { id: 'cabelo_curto_grisalho', val: 'curto_grisalho', nome: 'Curto com Grisalhos', preco: 0 },
      { id: 'cabelo_crespo', val: 'crespo', nome: 'Crespo Curto', preco: 0 },
      { id: 'cabelo_liso', val: 'liso', nome: 'Liso Repartido', preco: 0 },
    ],
  },
  pele: {
    label: 'Tom de Pele',
    itens: [
      { id: 'pele_media', val: '#C68642', nome: 'Pele Morena', preco: 0 },
      { id: 'pele_escura', val: '#7C4A27', nome: 'Pele Negra', preco: 0 },
      { id: 'pele_clara', val: '#F1C27D', nome: 'Pele Clara', preco: 0 },
    ],
  },
};

export function createAvatarSvg(avatar) {
  let background = '<rect width="120" height="120" fill="#E2E8F0"/>';
  if (avatar.fundo === 'biblioteca') {
    background = `
      <rect width="120" height="120" fill="#E6F4F1"/>
      <rect x="12" y="20" width="96" height="6" rx="2" fill="#99F6E4"/>
      <rect x="18" y="8" width="8" height="12" rx="1" fill="#0D9488"/>
      <rect x="28" y="10" width="9" height="10" rx="1" fill="#D97706"/>
      <rect x="82" y="9" width="8" height="11" rx="1" fill="#0284C7"/>
    `;
  } else if (avatar.fundo === 'entardecer') {
    background = '<rect width="120" height="120" fill="#FEF3C7"/><circle cx="90" cy="30" r="16" fill="#FDBA74" opacity="0.7"/>';
  } else if (avatar.fundo === 'noite') {
    background = '<rect width="120" height="120" fill="#0F172A"/><circle cx="24" cy="24" r="2" fill="#FDE047"/><circle cx="94" cy="20" r="2.5" fill="#FDE047"/><circle cx="84" cy="40" r="1.5" fill="#E2E8F0"/>';
  } else if (avatar.fundo === 'oficina') {
    background = '<rect width="120" height="120" fill="#EFF6FF"/><path d="M10 100 L110 100" stroke="#93C5FD" stroke-width="2" stroke-dasharray="4 3"/>';
  }

  let clothing = '<path d="M24 120 C24 88, 96 88, 96 120 Z" fill="#0D9488"/>';
  if (avatar.roupa === 'jaqueta_azul') {
    clothing = '<path d="M22 120 C22 87, 98 87, 98 120 Z" fill="#2563EB"/><rect x="53" y="90" width="14" height="30" fill="#F8FAFC"/>';
  } else if (avatar.roupa === 'jaleco') {
    clothing = '<path d="M22 120 C22 87, 98 87, 98 120 Z" fill="#FFFFFF"/><path d="M50 90 L60 108 L70 90" fill="#0284C7"/>';
  }

  let hair = '<path d="M38 52 C37 28, 83 28, 82 52 C78 39, 42 39, 38 52 Z" fill="#334155"/><path d="M38 50 C39 45, 43 43, 45 47" stroke="#94A3B8" stroke-width="2" fill="none" stroke-linecap="round"/>';
  if (avatar.cabelo === 'crespo') {
    hair = '<circle cx="44" cy="36" r="10" fill="#1E293B"/><circle cx="60" cy="32" r="11" fill="#1E293B"/><circle cx="76" cy="36" r="10" fill="#1E293B"/>';
  } else if (avatar.cabelo === 'liso') {
    hair = '<path d="M37 54 C36 26, 84 26, 83 54 C76 42, 48 40, 37 54 Z" fill="#1E293B"/>';
  }

  const glasses =
    avatar.oculos === 'leitura'
      ? '<g stroke="#1E293B" stroke-width="2" fill="rgba(255,255,255,0.2)"><rect x="43" y="53" width="13" height="9" rx="2.5"/><rect x="64" y="53" width="13" height="9" rx="2.5"/><line x1="56" y1="57" x2="64" y2="57"/></g>'
      : '';
  let accessory = '';
  if (avatar.acessorio === 'cafe') {
    accessory = '<g transform="translate(82, 92)"><rect x="0" y="4" width="16" height="18" rx="3" fill="#FFFFFF" stroke="#94A3B8" stroke-width="1.5"/><path d="M16 8 H20 A3 3 0 0 1 20 17 H16" fill="none" stroke="#94A3B8" stroke-width="2"/></g>';
  } else if (avatar.acessorio === 'caderno') {
    accessory = '<g transform="translate(18, 94)"><rect x="0" y="0" width="22" height="18" rx="2" fill="#FEF3C7" stroke="#D97706" stroke-width="1.5"/><line x1="5" y1="6" x2="17" y2="6" stroke="#D97706" stroke-width="1.5"/><line x1="5" y1="11" x2="14" y2="11" stroke="#D97706" stroke-width="1.5"/></g>';
  } else if (avatar.acessorio === 'fone') {
    accessory = '<path d="M36 56 C36 26, 84 26, 84 56" fill="none" stroke="#0D9488" stroke-width="4"/><rect x="33" y="50" width="6" height="13" rx="3" fill="#0F172A"/><rect x="81" y="50" width="6" height="13" rx="3" fill="#0F172A"/>';
  }

  return `<svg viewBox="0 0 120 120" class="w-full h-full block" xmlns="http://www.w3.org/2000/svg">${background}<rect x="52" y="76" width="16" height="18" rx="5" fill="${avatar.pele}"/>${clothing}<rect x="40" y="34" width="40" height="46" rx="19" fill="${avatar.pele}"/>${hair}<circle cx="50" cy="57" r="2.3" fill="#1E293B"/><circle cx="70" cy="57" r="2.3" fill="#1E293B"/>${glasses}<path d="M53 69 Q60 74 67 69" stroke="#7C2D12" stroke-width="2" stroke-linecap="round" fill="none"/>${accessory}</svg>`;
}
