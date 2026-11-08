"""Check the bootstrap and integrated task's deployment boundaries."""

import json
from pathlib import Path


def main():
    template = json.loads(Path(__file__).with_name('template.json').read_text())
    resources = template['Resources']
    task = resources['TaskDefinition']['Properties']
    gateway, cadastro, saneamento = task['ContainerDefinitions']
    assert gateway['Name'] == 'gateway'
    assert gateway['PortMappings'][0]['ContainerPort'] == 8080
    assert task['Cpu']['Fn::If'] == ['DomainServicesEnabled', '2048', '256']
    assert task['Memory']['Fn::If'] == ['DomainServicesEnabled', '8192', '512']
    for wrapped, name, port in [(cadastro, 'cadastro', 8001), (saneamento, 'saneamento', 8002)]:
        condition, container, disabled = wrapped['Fn::If']
        assert condition == 'DomainServicesEnabled'
        assert disabled == {'Ref': 'AWS::NoValue'}
        assert container['Name'] == name and container['Essential']
        assert 'PortMappings' not in container
        env = {item['Name']: item['Value'] for item in container['Environment']}
        if name == 'cadastro':
            assert env['CADASTRO_PDM_SEMANTIC_MODEL'] == {'Ref': 'PdmSemanticModelPath'}
            assert env['CADASTRO_PDM_SEMANTIC_REVISION'] == {'Ref': 'PdmSemanticModelRevision'}
            assert env['CADASTRO_PDM_SEMANTIC_DEVICE'] == 'cpu'
            assert env['OMP_NUM_THREADS'] == env['MKL_NUM_THREADS'] == '2'
            assert container['HealthCheck']['StartPeriod'] == 300
            assert env['CADASTRO_BIND_ADDR'] == f'127.0.0.1:{port}'
            assert env['CADASTRO_LLM_MODEL_CLASSIFICA'] == 'claude-sonnet-5-5'
            assert env['CADASTRO_LLM_MODEL_EXTRAI'] == 'claude-sonnet-5-5'
        else:
            assert env['SANEAMENTO_API_HOST'] == '127.0.0.1'
            assert env['SANEAMENTO_API_PORTA'] == str(port)
            assert env['CLAUDE_MODEL'] == 'claude-sonnet-5-5'
            assert container['Command'] == ['/app/.venv/bin/saneamento-api', '--host',
                                            env['SANEAMENTO_API_HOST'], '--porta',
                                            env['SANEAMENTO_API_PORTA']]
        assert {s['Name'] for s in container['Secrets']} == {'ANTHROPIC_API_KEY', 'INTERNAL_SERVICE_TOKEN'}
        assert all('${RuntimeSecretArn}:' in s['ValueFrom']['Fn::Sub'] for s in container['Secrets'])
    assert gateway['Secrets'][0]['Fn::If'][1]['Name'] == 'INTERNAL_SERVICE_TOKEN'
    assert gateway['Secrets'][1]['Fn::If'][1]['Name'] == 'GATEWAY_USERS_DATABASE_URL'
    assert gateway['Secrets'][1]['Fn::If'][1]['ValueFrom']['Fn::Sub'] == '${UserDatabaseSecretArn}:url::'
    role = resources['ApplicationRole']
    assert role['Condition'] == 'DomainServicesEnabled'
    statements = role['Properties']['Policies'][0]['PolicyDocument']['Statement']
    writes = next(s for s in statements if s.get('Action') == 's3:PutObject')
    assert all('/arquivos_originais/' not in r['Fn::Sub'] for r in writes['Resource'])
    deny = next(s for s in statements if s['Effect'] == 'Deny')
    assert set(deny['Action']) == {'s3:PutObject', 's3:DeleteObject', 's3:DeleteObjectVersion'}
    assert deny['Resource']['Fn::Sub'].endswith('/arquivos_originais/*')
    assert not any(s['Action'] == 'secretsmanager:GetSecretValue' for s in statements)
    ingress = resources['GatewaySecurityGroup']['Properties']['SecurityGroupIngress']
    assert len(ingress) == 1 and ingress[0]['FromPort'] == ingress[0]['ToPort'] == 8080
    assert ingress[0]['CidrIp'] == {'Ref': 'HealthAccessCidr'}
    policy = resources['ExecutionRole']['Properties']['Policies'][-2]['Fn::If']
    assert policy[0] == 'DomainServicesEnabled'
    assert policy[1]['PolicyDocument']['Statement'][0]['Resource'] == {'Ref': 'RuntimeSecretArn'}
    user_policy = resources['ExecutionRole']['Properties']['Policies'][-1]['Fn::If']
    assert user_policy[0] == 'UserDatabaseEnabled'
    assert user_policy[1]['PolicyDocument']['Statement'][0]['Resource'] == {'Ref': 'UserDatabaseSecretArn'}
    groups = resources['Service']['Properties']['NetworkConfiguration']['AwsvpcConfiguration']['SecurityGroups']
    assert groups[-1]['Fn::If'][1] == {'Ref': 'UserDatabaseClientSecurityGroupId'}
    assert 'CompleteUserDatabaseConfiguration' in template['Rules']
    assert resources['PrivateNamespace']['Properties']['Vpc'] == {'Ref': 'VpcId'}
    private_ingress = resources['FrontendGatewayIngress']['Properties']
    assert private_ingress['SourceSecurityGroupId'] == {'Ref': 'FrontendSecurityGroupId'}
    assert private_ingress['FromPort'] == private_ingress['ToPort'] == 8080
    assert 'CidrIp' not in private_ingress
    assert resources['GatewayDiscovery']['Properties']['DnsConfig']['DnsRecords'] == [{'Type': 'A', 'TTL': 10}]
    assert resources['Service']['Properties']['DesiredCount'] == 1
    print('PASS bootstrap, loopback domain ports, Sonnet settings, secret isolation and scoped S3 writes')


if __name__ == '__main__':
    main()
