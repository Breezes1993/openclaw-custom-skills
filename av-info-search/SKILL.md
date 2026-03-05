---
name: av-info-search
description: Searches for an AV designation number on manko.fun, navigates to the first result, and extracts the movie's information in Chinese.
---

# AV Info Search Skill

## Goal
To automate the process of searching for a specific designation number ("番号") on `manko.fun`, changing the language to Chinese, and extracting the details of the first search result.

## Input
This skill requires a single argument: the designation number (`keyword`) to search for.

## Workflow (SOP)

**Execute these steps in sequence. Do not deviate.**

**Step 1: Navigate to Search Page**
- Use the `browser` tool to navigate to the search results page.
- The URL must be constructed as: `https://manko.fun/searchresult?by=Title&keyword={keyword}`
- **Tool Call:**
  ```
  browser(action="navigate", profile="openclaw", targetUrl="https://manko.fun/searchresult?by=Title&keyword={keyword}")
  ```
- Store the `targetId` from the output for all subsequent steps.

**Step 2: Set Language to Chinese**
- After navigating, the page will be in English. Change it to Chinese by setting a `localStorage` item.
- **Tool Call:**
  ```
  browser(action="act", profile="openclaw", targetId="{targetId}", request={kind:"evaluate", fn:"localStorage.setItem('uiLanguage-1.0.0', 'zh')"})
  ```

**Step 3: Refresh the Page**
- To apply the language setting, refresh the page by navigating to the same search URL again.
- **Tool Call:**
  ```
  browser(action="navigate", profile="openclaw", targetId="{targetId}", targetUrl="https://manko.fun/searchresult?by=Title&keyword={keyword}")
  ```

**Step 4: Find and Click First Result**
- Take a snapshot of the now-Chinese search results page.
- **Tool Call:**
  ```
  browser(action="snapshot", profile="openclaw", targetId="{targetId}")
  ```
- In the snapshot output, find the first main element that contains the search result. Look for a clickable element, often a `generic` container with a `cursor=pointer` property, that contains the movie poster image.
- Identify the `ref` of this clickable element.
- Click this element to go to the details page.
- **Tool Call:**
  ```
  browser(action="act", profile="openclaw", targetId="{targetId}", request={kind:"click", ref:"{first_result_ref}"})
  ```

**Step 5: Extract Information from Details Page**
- After the click, you will be on the details page. Take a final snapshot.
- **Tool Call:**
  ```
  browser(action="snapshot", profile="openclaw", targetId="{targetId}")
  ```
- From this final snapshot, parse the content to extract the following information in Chinese:
  - **标题 (Title):** Look for a `heading` with `level=1`.
  - **演员 (Actor):** Look for the text following the "演员:" label.
  - **等级 (Rating):** Look for the text following the "等级:" label.
  - **视频时长 (Duration):** Look for the text following the "视频时长:" label.
  - **发布日期 (Release Date):** Look for the text following the "发布日期:" label.
  - **制作公司 (Maker):** Look for the text following the "制作公司:" label.
  - **类型 (Genres):** Look for the buttons under the "类型:" heading.
- Present this extracted information to the user in a formatted list.
