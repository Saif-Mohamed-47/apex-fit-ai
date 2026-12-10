import ApexMark from '@/components/ApexMark';

interface ApexLogoProps {
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showText?: boolean;
  className?: string;
}

export default function ApexLogo({ size = 'md', showText = true, className = '' }: ApexLogoProps) {
  const dimensions = {
    sm: { mark: 28, text: 'text-base', sub: 'text-[9.5px]' },
    md: { mark: 34, text: 'text-[17px]', sub: 'text-[10.5px]' },
    lg: { mark: 46, text: 'text-2xl', sub: 'text-xs' },
    xl: { mark: 60, text: 'text-3xl', sub: 'text-sm' },
  }[size];

  return (
    <div className={`flex items-center gap-2.5 text-[#131316] ${className}`}>
      <ApexMark size={dimensions.mark} />

      {showText && (
        <div className="leading-none">
          <h2 className={`font-black ${dimensions.text}`}>أبيكس فيت</h2>
          <p className={`${dimensions.sub} text-[#6B6B74] font-bold mt-1`}>منصة تدريب وتغذية</p>
        </div>
      )}
    </div>
  );
}
