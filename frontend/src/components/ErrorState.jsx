export default function ErrorState({ message, onRetry }) {
  return (
    <div className="state-message error-message" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}
