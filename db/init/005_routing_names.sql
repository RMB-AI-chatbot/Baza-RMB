-- Case routing: the unit names are shown to the public when they check a request's status,
-- so they must not say "(example)". Response times are internal and stay marked until RMB confirms them.
-- Safe to run on an existing database:
--   docker compose exec -T db psql -U baza -d baza < db/init/005_routing_names.sql
UPDATE cases.routing SET
    routed_to = CASE case_type
        WHEN 'grievance'             THEN 'Complaints and community relations'
        WHEN 'illegal_mining_report' THEN 'Inspection and enforcement unit'
        WHEN 'meeting_request'       THEN 'Investment promotion team'
        WHEN 'geodata_request'       THEN 'Geology and laboratory services'
        WHEN 'licence_status'        THEN 'Licensing department'
        WHEN 'legal_question'        THEN 'Legal unit'
        WHEN 'general_enquiry'       THEN 'Customer care'
        ELSE routed_to END,
    expected_response_time = replace(expected_response_time, '(example)', '(to be confirmed by RMB)')
WHERE routed_to LIKE '%(example)%' OR expected_response_time LIKE '%(example)%';

UPDATE cases.cases c SET routed_to = r.routed_to
FROM cases.routing r
WHERE c.case_type = r.case_type AND c.routed_to LIKE '%(example)%';
