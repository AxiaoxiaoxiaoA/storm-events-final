-- Q1: Which event types caused the most injuries in 2006-2023?
SELECT t.event_type_name,
       COUNT(*) AS events,
       SUM(e.injuries_direct + e.injuries_indirect) AS injuries,
       SUM(e.damage_property) AS property_damage,
       COUNT(e.damage_property) AS damage_reported
FROM events e
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY injuries DESC
LIMIT 15;

-- Q2: Which event types had the most reported property damage in 2006-2023?
SELECT t.event_type_name,
       COUNT(*) AS events,
       SUM(e.damage_property) AS property_damage
FROM events e
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY property_damage DESC
LIMIT 15;

-- Q3: Where were people killed in 2006-2023?
SELECT f.fatality_location,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY f.fatality_location
ORDER BY fatalities DESC;

-- Q4: How do fatality locations differ by event type in 2006-2023?
SELECT t.event_type_name,
       f.fatality_location,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name, f.fatality_location
ORDER BY t.event_type_name, fatalities DESC;

-- Q5: Which events had property damage above the 2006-2023 average?
SELECT e.event_id,
       e.state,
       t.event_type_name,
       e.damage_property
FROM events e
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
  AND e.damage_property > (
      SELECT AVG(damage_property)
      FROM events
      WHERE year BETWEEN 2006 AND 2023
  )
ORDER BY e.damage_property DESC
LIMIT 15;

-- Q6: Which event types had no fatalities in 2006-2023?
SELECT t.event_type_name
FROM event_types t
WHERE t.event_type_id NOT IN (
    SELECT e.event_type_id
    FROM events e
    JOIN fatalities f ON f.event_id = e.event_id
    WHERE e.year BETWEEN 2006 AND 2023
)
ORDER BY t.event_type_name;

-- Q7: Which event types had the most fatalities in 2006-2023?
SELECT t.event_type_name,
       COUNT(*) AS fatalities
FROM fatalities f
JOIN events e ON e.event_id = f.event_id
JOIN event_types t ON t.event_type_id = e.event_type_id
WHERE e.year BETWEEN 2006 AND 2023
GROUP BY t.event_type_name
ORDER BY fatalities DESC
LIMIT 15;
