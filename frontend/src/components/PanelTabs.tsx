interface Props<T extends string> { tabs: [T, string][]; value: T; onChange: (t: T) => void }

export default function PanelTabs<T extends string>({ tabs, value, onChange }: Props<T>) {
  return (
    <div className="flex w-fit gap-1 border-b-2 border-ink">
      {tabs.map(([id, label]) => (
        <button key={id} onClick={() => onChange(id)} className={`-mb-[2px] rounded-t-md border-2 px-4 py-2 text-sm font-semibold transition ${value === id ? 'border-ink border-b-paper bg-paper text-ink' : 'border-transparent text-ink-3 hover:text-ink'}`}>{label}</button>
      ))}
    </div>
  )
}
