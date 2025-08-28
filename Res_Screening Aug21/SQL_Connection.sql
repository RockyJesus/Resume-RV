create schema resume_screening;

use resume_screening; 
 
 
CREATE TABLE  applications (
    -- Personal Information from the form
    fullName VARCHAR(255) NOT NULL,
    dob DATE NOT NULL,
    college VARCHAR(255) NOT NULL,
    phone VARCHAR(20) NOT NULL,
    email VARCHAR(255) NOT NULL PRIMARY KEY,
    cgpa DECIMAL(4, 2) NOT NULL, -- Allows values like 9.95
    
    -- Social media profiles (can be left empty)
    linkedin VARCHAR(255),
    github VARCHAR(255),
    
    file_name VARCHAR(255),
    file_data LONGBLOB,
    
    -- Automatically records the time of submission
    submission_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
drop table  applications;
select * from applications;