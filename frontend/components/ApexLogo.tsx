import Image from 'next/image';

interface ApexLogoProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showText?: boolean;
  className?: string;
}

export default function ApexLogo({ size = 'md', showText = true, className = '' }: ApexLogoProps) {
  const dimensions = {
    sm: { box: 'w-8 h-8', img: 32, text: 'text-base', sub: 'text-[9.5px]' },
    md: { box: 'w-10 h-10', img: 40, text: 'text-[17px]', sub: 'text-[10.5px]' },
    lg: { box: 'w-14 h-14', img: 56, text: 'text-2xl', sub: 'text-xs' },
    xl: { box: 'w-20 h-20', img: 80, text: 'text-3xl', sub: 'text-sm' },
  }[size];

  return (
    <div className={`flex items-center gap-2.5 ${className}`}>
      <div className={`relative ${dimensions.box} rounded-xl overflow-hidden border border-[#E9E9EB] shrink-0`}>
        <Image
          src="/images/apex_brand_logo.jpg"
          alt=""
          fill
          sizes="80px"
          priority
          className="object-cover"
        />
      </div>

      {showText && (
        <div className="leading-none">
          <h2 className={`font-black text-[#131316] ${dimensions.text}`}>أبيكس فيت</h2>
          <p className={`${dimensions.sub} text-[#7B7B84] font-bold mt-1`}>منصة تدريب وتغذية</p>
        </div>
      )}
    </div>
  );
}
