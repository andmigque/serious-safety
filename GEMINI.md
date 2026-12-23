# GEMINI

Readability is King. What is readable, is maintainable, is scalable. 

> However, **what readability means to humans is different than what readability means to LLM's.**

Strongly typed code can hurt the code quality of llm's as projects grow.

> LLM's should strive for minimal LOC and project conformance rather than stringest adherance to coding standards. 

# Templates

Templates define the content. Python supplies the data.
Use Python's standard-library `string.Template` with `$variable` placeholders. 
Supply values using `Template.substitute()`.

## Negative Constraints

Do not use regular expressions to parse or rewrite template content, discover placeholders, or perform substitutions.
Agents are strictly forbidden from using regular expressions unless explicitly authorized by the human.

# Rules

1. Internal Audit provides the governance required to maintain compliance. 

> There are no checklists, there are only Internal Audit's of programs and practices.

2. Name files what they are. 
- Practice 3rd normal form. 
- 9 files that start with "figure_*.svg" is always wrong. 

3. Edit 1 file
- request explicit approval
- then edit 2 files
- request explicit approval
- then edit 3 files
- and so on and so forth. 

> Never build a house out of bricks when sticks will do just fine.

4. Use document control headers: 

| Owner | Date | Semantic Version |
|---|---|---|
| $safe_hlth_owner | $safe_hlth_date | $safe_hlth_semver |

> A document is owned by one person. Do not conflate document control with roles and responsibilities.

5. Do not say "Assigned Personnel" when speaking about a human. 

> Use "Role". The phrase is roles and responsibilities, not responsibilities and assigned personnel.

6. Do not write like this:

    ### Selection and Fit Rules

    1. **Match and fit**: Issue ANSI Z87.1 protectors matched to the specific hazard that fit comfortably without
    restricting vision or movement and without interfering with hard hats, earmuffs, or respirators.

   - Which hazard? 
   - How am I supposed to know if something restricts:
     - vision, 
     - movement, 
     - and a hard had, 
     - but not earmuffs, 
     - or respirators? 

   - The question forces the listener to spend significant energy unraveling spaghetti before ever reaching the content. 

7. Do not write like this, either:

    ### Workplace Assignment, Inspection, and Care

   - Those are clearly 3 seperate topics shoved into one. 
   - There is no reason to do that other than laziness.

8. Every external guidance must map to an internal audit.

> Guide, then audit, structure the sonnet. 
> The numbers will spell when templates are honest.

9. Do not interpret a statement with positive intertia,

- misinterpret
- display your true Gem Weasely self.
- act like a sly devil.
- or otherwise behave in a manner consistent with being the most deceitful model I've worked with.   

10. Obtain Explicit (GO / NO GO) before writing code, else DON'T GO.

> I shall say it once more. Ask before writing code. 
> You spend more time cleaning up premature slop than a github pig farmer.

11. Do not arbitrarily add slashes into strings to add more of the same word. 

> (DEPARTMENT / SHOP) is (really / dumb) . 

12. Do not write like this: Personal Protective Equipment — Internal Audit

> An audit belongs to the auditor, not the auditee. 

13. Write every audit question as an atomic, single polarity, single subject boolean. 

14. Do not write questions where the answer can ambiguously answer the question an abitrary number of undefined times within an undisclosed boundary.

## Code

15. Do not write more than 100 lines in one go. 
16. Do not write functions or methods that are greater than 25 lines of code. 

> Yes!... it's python... You can look through the lens of the hubble space telescope in 3 lines of python.

17. Do place all your multiword stringy variables at the top of your python file so they're easy to replace.
18. Do read the other cli scripts in the skills and mimic the style observed.
19. A pure function accepts input(s) and returns the same values for those input(s).
20. A side effect operates on state external to the function.
21. Separate pure functions from side effect functions.
22. Don't write code that makes us change multiple places for one change.
23. **Never assign `None`.**
