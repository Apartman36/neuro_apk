export const STATUS_LABELS: Record<string, string> = {
  consultation_completed: "Консультация завершена",
  callback_required: "Нужен созвон",
  ticket_required: "Требуется оформление заявки",
  operator_required: "Передать оператору",
  insufficient_information: "Недостаточно данных"
};

export const CATEGORY_LABELS: Record<string, string> = {
  general_info: "Общая информация",
  fgis_semenovodstvo: "ФГИС Семеноводство",
  call_center: "Колл-центр",
  documents: "Документы",
  training: "Обучение",
  technical_support: "Техническая поддержка",
  website_request: "Заявка на сайт",
  edo_request: "Заявка на СЭДО",
  other: "Другое"
};

export const STATUS_OPTIONS = Object.entries(STATUS_LABELS);
export const CATEGORY_OPTIONS = Object.entries(CATEGORY_LABELS);

