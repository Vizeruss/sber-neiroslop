export async function api(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const error = new Error(`Ошибка API ${response.status}`);
    error.status = response.status;
    throw error;
  }
  if (response.status === 204) return null;
  return response.json();
}

export function getRequestError(error) {
  if (error.status === 422) {
    return "Запрос отклонён проверкой SQL. Переформулируйте вопрос.";
  }
  if (error.status === 429) {
    return "Слишком много запросов подряд. Подождите минуту и повторите.";
  }
  if (error.status === 503) {
    return "LLM недоступна. Проверьте API-ключ и модель. Обзор работает независимо.";
  }
  return "Не удалось выполнить запрос. Проверьте соединение и повторите.";
}
