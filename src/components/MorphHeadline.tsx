import { Fragment } from 'react'

export function MorphHeadline({ text }: { text: string }) {
  const words = text.split(' ')
  let index = 0

  return (
    <h1 className="headline" aria-label={text} key={text}>
      {words.map((word, wordIndex) => (
        <Fragment key={`${word}-${wordIndex}`}>
          <span className="headline__word" aria-hidden="true">
            {word.split('').map((char) => {
              const delay = index * 7
              index += 1
              return (
                <span key={`${char}-${index}`} className="headline__char" style={{ animationDelay: `${delay}ms` }}>
                  {char}
                </span>
              )
            })}
          </span>
          {wordIndex < words.length - 1 ? ' ' : null}
        </Fragment>
      ))}
    </h1>
  )
}
