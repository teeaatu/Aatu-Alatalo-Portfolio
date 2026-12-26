import { parseLocalizedField, resolveImagePaths, type Lang } from './gallery-config';

function picture(entry: any, lang: Lang) {
  const { src, srcMob, full } = resolveImagePaths(entry.kuva);
  const w = Number(entry.width) || 3000;
  const h = Number(entry.height) || 2000;
  // The long edge of the R2 and local variants is fixed, so portraits are narrower.
  const ratio = Math.min(1, w / h);
  const small = Math.min(w, Math.round((full.startsWith('http') ? 600 : 800) * ratio));
  const large = Math.min(w, Math.round(1600 * ratio));
  const srcset = [`${srcMob} ${small}w`, large > small ? `${src} ${large}w` : '', w > large ? `${full} ${w}w` : '']
    .filter(Boolean).join(', ');
  return { src, srcset, full, thumb: srcMob, width: w, height: h, alt: parseLocalizedField(entry.alt_text || '', lang) };
}

export function toViewerItems(dataset: any[], lang: Lang) {
  return dataset
    .filter(item => item.tyyppi !== 'teksti' && (item.kuva || item.images?.length))
    .map(item => ({
      images: (item.layout === 'diptych' ? item.images : [item]).map((e: any) => picture(e, lang)),
      title: parseLocalizedField(item.otsikko || '', lang),
      place: parseLocalizedField(item.paikka || '', lang),
      series: item.series || 'all',
    }));
}
