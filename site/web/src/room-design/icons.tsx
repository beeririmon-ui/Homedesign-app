/** The small signs of the page, in the site's one family (components/Icons.tsx: a grid of 24, one stroke). Decorative: the
 *  control that holds one has its name. The things of a room are illustrations (illustrations.tsx). */
import { Icon, IconBack, IconCheck } from '../components/Icons';

export const IconGallery = () => (
  <Icon>
    <path d="M4 5h16v14H4zM4 16l4.500-5 4 4.500 2.500-2.500 5 4.500M15.500 9h.010" />
  </Icon>
);
export const IconUpload = () => (
  <Icon>
    <path d="M12 16V4.500M7.500 9 12 4.500 16.500 9M4.500 15v4.500h15V15" />
  </Icon>
);
export const IconShare = () => (
  <Icon>
    <path d="M12 14V4M8 7.500 12 3.500l4 4M6 11H5v9h14v-9h-1" />
  </Icon>
);
/** ✦, the mark of a picture that is made */
export const IconSpark = () => (
  <Icon fill>
    <path d="M12 2.500c.900 5.200 4.300 8.600 9.500 9.500-5.200.900-8.600 4.300-9.500 9.500-.900-5.200-4.300-8.600-9.500-9.500 5.200-.900 8.600-4.300 9.500-9.500z" />
  </Icon>
);
/** one thing in the place of another */
export const IconSwap = () => (
  <Icon>
    <path d="M5 9h13M14.500 5.500 18 9l-3.500 3.500M19 15.500H6M9.500 12 6 15.500 9.500 19" />
  </Icon>
);
export { IconBack, IconCheck };
