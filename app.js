const data = window.SCHEDULE_DATA;

const form = document.getElementById("lookup-form");
const dateInput = document.getElementById("date-input");
const periodInput = document.getElementById("period-input");
const metaText = document.getElementById("meta-text");
const resultSummary = document.getElementById("result-summary");
const resultList = document.getElementById("result-list");

const labels = {
  weekdays: {
    1: "\u4e00",
    2: "\u4e8c",
    3: "\u4e09",
    4: "\u56db",
    5: "\u4e94",
  },
  blocks: {
    1: "\u4e00\u4e8c\u8282",
    2: "\u4e00\u4e8c\u8282",
    3: "\u4e09\u56db\u8282",
    4: "\u4e09\u56db\u8282",
    5: "\u4e94\u516d\u8282",
    6: "\u4e94\u516d\u8282",
    7: "\u4e03\u516b\u8282",
    8: "\u4e03\u516b\u8282",
    9: "\u4e5d\u5341\u8282",
    10: "\u4e5d\u5341\u8282",
  },
  weekendOnly:
    "\u662f\u5468\u672b\uff0c\u5f53\u524d\u8868\u683c\u53ea\u6709\u5468\u4e00\u5230\u5468\u4e94\u7684\u6570\u636e\u3002",
  outOfRange:
    "\u5bf9\u5e94\u7684\u5468\u6b21\u4e0d\u5728\u5f53\u524d\u7a7a\u8bfe\u8868\u8303\u56f4\u5185\u3002",
  noResult: "\u6ca1\u6709\u67e5\u5230\u7a7a\u8bfe\u4eba\u5458\u3002",
  metaPrefix:
    "\u5df2\u8f7d\u5165 ",
  metaMiddle:
    " \u4f4d\u6210\u5458\u7684\u7a7a\u8bfe\u4fe1\u606f\uff0c\u6e90\u6587\u4ef6\uff1a",
};

function parseLocalDate(dateString) {
  const [year, month, day] = dateString.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function formatDisplayDate(dateString) {
  const [year, month, day] = dateString.split("-");
  return `${year}\u5e74${month}\u6708${day}\u65e5`;
}

function getWeekInfo(dateString) {
  const targetDate = parseLocalDate(dateString);
  const semesterStart = parseLocalDate(data.semesterStart);
  const diffDays = Math.floor((targetDate - semesterStart) / (24 * 60 * 60 * 1000));
  const weekday = targetDate.getDay();

  if (weekday === 0 || weekday === 6) {
    return { weekend: true, weekday };
  }

  return {
    weekend: false,
    weekNumber: Math.floor(diffDays / 7) + 1,
    weekday,
    weekdayLabel: labels.weekdays[weekday],
  };
}

function getBlockLabel(period) {
  return labels.blocks[period];
}

function renderEmpty(message) {
  resultSummary.textContent = message;
  resultList.className = "result-list empty";
  resultList.textContent = "";
}

function renderPeople(people) {
  resultList.className = "result-list";
  resultList.innerHTML = people
    .map(
      (person) => `
        <article class="person-card">
          <p class="person-name">${person.name}</p>
          <span class="person-dept">${person.department}</span>
        </article>
      `,
    )
    .join("");
}

function runLookup(dateString, period) {
  const weekInfo = getWeekInfo(dateString);
  const displayDate = formatDisplayDate(dateString);
  const blockLabel = getBlockLabel(period);

  if (weekInfo.weekend) {
    renderEmpty(`${displayDate}${labels.weekendOnly}`);
    return;
  }

  if (weekInfo.weekNumber < 1 || weekInfo.weekNumber > 19) {
    renderEmpty(`${displayDate}${labels.outOfRange}`);
    return;
  }

  const matches = data.entries
    .filter(
      (entry) =>
        entry.weekday === weekInfo.weekday &&
        entry.block === blockLabel &&
        entry.weeks.includes(weekInfo.weekNumber),
    )
    .sort((left, right) => {
      if (left.department !== right.department) {
        return left.department.localeCompare(right.department, "zh-CN");
      }
      return left.name.localeCompare(right.name, "zh-CN");
    });

  if (!matches.length) {
    renderEmpty(
      `${displayDate} \u7b2c${period}\u8282\u5c5e\u4e8e${blockLabel}\uff0c\u662f\u5468${weekInfo.weekdayLabel}\u3001\u7b2c${weekInfo.weekNumber}\u5468\u3002${labels.noResult}`,
    );
    return;
  }

  resultSummary.textContent =
    `${displayDate} \u7b2c${period}\u8282\u5c5e\u4e8e${blockLabel}\uff0c` +
    `\u662f\u5468${weekInfo.weekdayLabel}\u3001\u7b2c${weekInfo.weekNumber}\u5468\u3002 ` +
    `\u67e5\u8be2\u5230 ${matches.length} \u4f4d\u7a7a\u8bfe\u540c\u5b66\u3002`;

  renderPeople(matches);
}

function setToday() {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  dateInput.value = `${year}-${month}-${day}`;
}

metaText.textContent = `${labels.metaPrefix}${data.personCount}${labels.metaMiddle}${data.sourceFile}`;

setToday();

form.addEventListener("submit", (event) => {
  event.preventDefault();
  runLookup(dateInput.value, Number(periodInput.value));
});
