---------------------------------------------------------------------
-- Exercises (TSQLV4 & Custom DDL)
---------------------------------------------------------------------

USE TSQLV4;
GO

-- 1
-- Return orders placed in June 2015
SELECT
    o.orderid,
    o.orderdate,
    o.custid,
    o.empid
FROM Sales.Orders AS o
WHERE o.orderdate >= '20150601'
  AND o.orderdate < '20150701';
GO

-- 2
-- Return orders placed on the last day of the month
SELECT
    o.orderid,
    o.orderdate,
    o.custid,
    o.empid
FROM Sales.Orders AS o
WHERE o.orderdate = EOMONTH(o.orderdate);
GO

-- 3
-- Return employees with last name containing the letter 'e' twice or more
SELECT
    e.empid,
    e.firstname,
    e.lastname
FROM HR.Employees AS e
WHERE e.lastname LIKE '%e%e%';
GO

-- 4
-- Return orders with total value(qty*unitprice) greater than 10000 sorted by total value
SELECT
    od.orderid,
    SUM(od.qty * od.unitprice) AS totalvalue
FROM Sales.OrderDetails AS od
GROUP BY od.orderid
HAVING SUM(od.qty * od.unitprice) > 10000
ORDER BY totalvalue DESC;
GO

-- 5
-- Return employees with a last name that starts with a lower case letter
SELECT
    e.empid,
    e.lastname
FROM HR.Employees AS e
WHERE e.lastname COLLATE Latin1_General_CS_AS LIKE '[abcdefghijklmnopqrstuvwxyz]%';
GO

-- 6
-- Explain the difference between the two queries
/*
1-so'rov (WHERE): Guruhlashdan (GROUP BY) oldin faqat 2016-yil 1-maygacha bo'lgan buyurtmalarni filtrlaydi va har bir xodimning o'sha sanagacha qilgan buyurtmalari sonini qaytaradi.
2-so'rov (HAVING): Avval barcha buyurtmalarni xodimlar bo'yicha guruhlaydi, so'ngra faqat oxirgi buyurtmasi 2016-yil 1-maydan oldin bo'lgan (ya'ni shu sanadan keyin umuman buyurtma olmagan) xodimlarni va ularning jami buyurtmalarini qaytaradi.
*/
GO

-- 7
-- Return the three ship countries with the highest average freight for orders placed in 2015
SELECT TOP (3)
    o.shipcountry,
    AVG(o.freight) AS avgfreight
FROM Sales.Orders AS o
WHERE o.orderdate >= '20150101'
  AND o.orderdate < '20160101'
GROUP BY o.shipcountry
ORDER BY avgfreight DESC;
GO

-- 8
-- Calculate row numbers for orders based on order date ordering for each customer separately
SELECT
    o.custid,
    o.orderdate,
    o.orderid,
    ROW_NUMBER() OVER (PARTITION BY o.custid ORDER BY o.orderdate, o.orderid) AS rownum
FROM Sales.Orders AS o
ORDER BY o.custid, rownum;
GO

-- 9
-- Figure out and return for each employee the gender based on the title of courtesy
SELECT
    e.empid,
    e.firstname,
    e.lastname,
    e.titleofcourtesy,
    CASE e.titleofcourtesy
        WHEN 'Ms.'  THEN 'Female'
        WHEN 'Mrs.' THEN 'Female'
        WHEN 'Mr.'  THEN 'Male'
        ELSE 'Unknown'
    END AS gender
FROM HR.Employees AS e;
GO

-- 10
-- Return for each customer the customer ID and region, sort by region with NULLs last
SELECT
    c.custid,
    c.region
FROM Sales.Customers AS c
ORDER BY
    CASE WHEN c.region IS NULL THEN 1 ELSE 0 END,
    c.region;
GO

-- 11
-- Write a query that returns all orders placed on the last day of activity in the Orders table
SELECT
    o.orderid,
    o.orderdate,
    o.custid,
    o.empid
FROM Sales.Orders AS o
WHERE o.orderdate = (SELECT MAX(o2.orderdate) FROM Sales.Orders AS o2);
GO

-- 12
-- Write a query that returns all orders placed by the customer(s) who placed the highest number of orders
SELECT
    o.custid,
    o.orderid,
    o.orderdate,
    o.empid
FROM Sales.Orders AS o
WHERE o.custid IN (
    SELECT TOP (1) WITH TIES o2.custid
    FROM Sales.Orders AS o2
    GROUP BY o2.custid
    ORDER BY COUNT(*) DESC
);
GO

-- 13
-- Write a query that returns employees who did not place orders on or after May 1st, 2016
SELECT
    e.empid,
    e.firstname AS FirstName,
    e.lastname
FROM HR.Employees AS e
WHERE e.empid NOT IN (
    SELECT o.empid
    FROM Sales.Orders AS o
    WHERE o.orderdate >= '20160501'
);
GO

-- 14
-- Write a query that returns countries where there are customers but not employees
SELECT DISTINCT c.country
FROM Sales.Customers AS c
WHERE c.country NOT IN (
    SELECT e.country
    FROM HR.Employees AS e
)
ORDER BY c.country;
GO

-- 15
-- Write a query that returns for each customer all orders placed on the customer's last day of activity
SELECT
    o1.custid,
    o1.orderid,
    o1.orderdate,
    o1.empid
FROM Sales.Orders AS o1
WHERE o1.orderdate = (
    SELECT MAX(o2.orderdate)
    FROM Sales.Orders AS o2
    WHERE o2.custid = o1.custid
)
ORDER BY o1.custid;
GO

-- 16
-- Write a query that returns customers who placed orders in 2015 but not in 2016
SELECT
    c.custid,
    c.companyname
FROM Sales.Customers AS c
WHERE EXISTS (
    SELECT 1
    FROM Sales.Orders AS o
    WHERE o.custid = c.custid
      AND o.orderdate >= '20150101'
      AND o.orderdate < '20160101'
)
AND NOT EXISTS (
    SELECT 1
    FROM Sales.Orders AS o
    WHERE o.custid = c.custid
      AND o.orderdate >= '20160101'
      AND o.orderdate < '20170101'
)
ORDER BY c.custid;
GO

-- 17
-- Write a query that returns customers who ordered product 12
SELECT
    c.custid,
    c.companyname
FROM Sales.Customers AS c
WHERE EXISTS (
    SELECT 1
    FROM Sales.Orders AS o
    INNER JOIN Sales.OrderDetails AS od
        ON o.orderid = od.orderid
    WHERE o.custid = c.custid
      AND od.productid = 12
)
ORDER BY c.companyname;
GO

-- 18
-- Write a query that calculates a running total qty for each customer and month using subqueries
SELECT
    co1.custid,
    co1.ordermonth,
    co1.qty,
    (
        SELECT SUM(co2.qty)
        FROM Sales.CustOrders AS co2
        WHERE co2.custid = co1.custid
          AND co2.ordermonth <= co1.ordermonth
    ) AS runqty
FROM Sales.CustOrders AS co1
ORDER BY co1.custid, co1.ordermonth;
GO

-- 19
-- Explain the difference between IN and EXISTS
/*
IN operatori qiymatni ro'yxat yoki ichki so'rov (subquery) qaytargan barcha qiymatlar bilan solishtiradi (uch qiymatli mantiq: TRUE, FALSE, UNKNOWN) va ichki so'rovda NULL qiymat bo'lsa, NOT IN kutilmagan bo'sh natija qaytarishi mumkin.
EXISTS esa ichki so'rov kamida bitta qator qaytarish-qaytarmasligini tekshiradi (ikki qiymatli mantiq: TRUE yoki FALSE), NULL qiymatlardan ta'sirlanmaydi va mos keluvchi birinchi qator topilishi bilanoq qidiruvni to'xtatadi.
*/
GO

-- 20
-- Write a query that returns for each order the number of days that passed since the same customer’s previous order
SELECT
    o.custid,
    o.orderdate,
    o.orderid,
    DATEDIFF(
        DAY,
        LAG(o.orderdate) OVER (PARTITION BY o.custid ORDER BY o.orderdate, o.orderid),
        o.orderdate
    ) AS diff
FROM Sales.Orders AS o
ORDER BY o.custid, o.orderdate, o.orderid;
GO

---------------------------------------------------------------------
-- Custom DDL Exercises (21 - 22)
---------------------------------------------------------------------

-- 21
-- Find 3 lowest paid employees who have finished at least 3 projects
SELECT TOP (3)
    e.ID,
    e.Name,
    e.Salary
FROM dbo.Employee AS e
INNER JOIN dbo.Projects AS p
    ON e.ID = p.Employee_ID
GROUP BY e.ID, e.Name, e.Salary
HAVING COUNT(p.Project_ID) >= 3
ORDER BY e.Salary ASC;
GO

-- 22
-- Find the Parent who have both male and female children
SELECT
    tp.Parent
FROM dbo.tblPerson AS tp
GROUP BY tp.Parent
HAVING COUNT(DISTINCT tp.ChildGender) = 2;
GO