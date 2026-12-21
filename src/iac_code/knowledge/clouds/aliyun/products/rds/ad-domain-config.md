# RDS SQL Server AD 域配置与变更排查

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。

`ALIYUN::RDS::ADInfo` 由资源栈为 RDS SQL Server 实例配置 Active Directory 域信息（接入自建 AD 域），不是只读查询；只读取实例信息改用 `DATASOURCE::RDS::DBInstance`，见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。 [ADInfo 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo) · [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain)

## 何时采用

- **首次接入**：目标 SQL Server 实例尚未配置 AD 域，由本资源栈完成域信息配置，五项必填输入一次给齐。
- **既有配置变更**：实例已接入 AD 域，要迁移域控、改域名、换域账号或轮换域密码。先走下方「既有配置变更判定」，不要把直接修改模板输入当作原地更新；跨实例迁移读 [迁移 AD 域配置并保护既有域配置](knowledge://clouds/aliyun/products/rds/ad-domain-migration.md)。
- **只查询实例信息**：不配置域，用数据源类型；ADInfo 不承担查询职责。

## 依赖与首次配置核对

- 依赖既有 RDS SQL Server 实例与自建 AD 域：`DBInstanceId` 指向目标实例，可绑定同栈 `ALIYUN::RDS::DBInstance` 或数据源 `Fn::GetAtt` 返回的 `DBInstanceId`；`ADServerIpAddress` 为域控 IP，必须与实例处于同一专有网络（VPC）；`ADDNS`（域名）、`ADAccountName`（域账号）、`ADPassword`（域密码）取自域侧信息。实例引擎/版本是否支持接入自建域、域控可达性按接入自建域文档核对，本页不推断支持的实例系列或版本范围。
- 域控位置两套口径：接入自建域文档要求实例与域控双向网络可达、不限部署位置（ECS、其他云平台或本地 IDC）；本资源 `ADServerIpAddress` 则须与实例同 VPC。域控跨网络时先核实双向可达与接入路径（本资源声明或控制台/API），不据产品文档放宽资源约束，也不据资源约束否定产品能力。
- 接入前提按官方接口说明核对：实例规格为通用型或独享型（不支持共享型），计费方式为包年包月或按量付费（不支持 Serverless），配置需由阿里云主账号执行。前提不满足时先按官方文档调整规格或计费方式、改用主账号执行，不靠改模板输入绕过。 [ModifyADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-modifyadinfo-sqlserver)
- 通过 AD 自建域创建的 System Admin 或主机账号类账号，权限超出 RDS 控制范围，官方说明此类实例无法保证 SLA；有可用性承诺要求时先评估该影响。
- 五项属性均为必填 `String`，没有整数、对象或列表输入，对应参数不声明 `Number` 或 `Json`，也不因取值形似数字而改类型。
- 域密码用无 `Default` 的 `String` 参数并设 `NoEcho: true`；输出与日志不回显密码。
- `Properties` 键固定用官方属性名，每项绑定各自的业务取值；域账号、域密码等不得复用控制启用/暂停的流程开关参数，开关只用于 `Conditions`。绑定错位与下游引用排查见下方「常见故障与配置排查」。
- 返回值官方仅 `DBInstanceId`（RDS 实例 ID）、`ADDNS`（域名），用 `Fn::GetAtt` 读取，数组第一项填资源逻辑 ID 而非实例 ID；不推断 `Ref` 的返回形态，不借用创建型 `ALIYUN::RDS::DBInstance` 或数据源的返回属性，也不用输入参数顶替。按条件启用本资源时，消费其返回值的输出与下游须与资源同处有效分支，条件名与操作数由调用方给出。

最小局部片段（非完整模板，参数名与逻辑 ID 由调用方约定）：

```json
{"ADDomainPassword": {"Type": "String", "NoEcho": true}}
```

## 既有配置变更判定

官方资源定义中 `ADServerIpAddress`、`ADDNS`、`DBInstanceId`、`ADAccountName`、`ADPassword` 五项输入的「允许更新」均为否。判定与操作顺序：

1. 先核实目标实例当前的 AD 域配置（现用域控、域名、域账号与目标实例），确认本次是首次接入还是改动既有域信息。查现状用 [DescribeADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-describeadinfo-sqlserver)（必填 `DBInstanceId`、`RegionId`，返回示例含 `ADStatus`、`ADDNS`、`ADServerIpAddress`、`UserName`、`AbnormalReason`，完整返回定义见该文档），控制台路径见接入自建域文档。本资源的 `Fn::GetAtt` 只有 `ADDNS`、`DBInstanceId`，数据源官方返回属性也没有域控 IP、域账号等域字段，两者都不能用来还原现网域配置。
2. 首次接入按上一节核对输入后配置。
3. 既有配置下，迁移域控（改 `ADServerIpAddress`）、改域名（`ADDNS`）、更换目标实例（`DBInstanceId`）、换域账号（`ADAccountName`）、轮换域密码（`ADPassword`）任一项都触发该限制：修改模板输入不构成原地更新，不能把「改参数值＋更新资源栈」当作域变更手段。只轮换域密码或换域账号也不例外；域侧与实例侧如何同步按官方域变更路径核实，未核实前标注待确认。
4. 域侧变更走 SQL Server 官方路径：[ModifyADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-modifyadinfo-sqlserver) 修改实例的 AD 域信息，[DeleteADSetting](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-deleteadsetting-sqlserver) 将实例退出所在域，两者必填 `DBInstanceId`、`RegionId`。`ModifyADInfo` 的 `ADDNS`、`ADServerIpAddress`、`ADAccountName`、`ADPassword` 在 API 中为可选，与本资源五项必填是两套约束，不互相套用。
5. 换域有先后顺序：`ModifyADInfo` 的 `InvalidOperation.Add` 说明「当前实例已经加入ad域，如果要加入其他ad域，请移除之前添加的ad域」，`InvalidOperation.Remove`（`DeleteADSetting` 中为 `InvalidOperation.Invalid`）说明退出域仅在实例已在域中时有效。迁移域控或改域名前先按现状决定退出域与重新加入的顺序，不对已入域实例直接重复提交加入操作。
6. 官方接口说明写明「加入或退出AD域的操作都需要重启Windows操作系统」，建议在业务低峰期执行。该说明针对域操作本身；官方 ROS 资源页未给出这些输入变化后的处理分支，仍不能据此推断资源栈会替换、重建实例或停机，未核实前在方案中标注待确认。查 [RDS SQL Server 实例接入自建域](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/connect-an-apsaradb-rds-for-sql-server-instance-to-a-self-managed-domain) 与对应引擎文档，仍不明确时标注未核实。
7. 变更后复核：域侧操作完成后再查 `DescribeADInfo`，核对 `ADDNS`、`ADServerIpAddress` 与 `ADStatus`、`AbnormalReason` 是否已反映目标域配置且无异常，再决定是否继续下游编排；资源栈更新成功不能代替这一步。

## 常见故障与配置排查

先按「既有配置变更判定」分清首次配置与既有变更：已入域实例的域信息改动先走变更判定，不进入普通重试。其余按序核对；静态校验失败先修类型、绑定、参数类型或输出引用，运行态失败先查 `DescribeADInfo` 与接入前提。命中并修复根因后再重查，不重复提交同一错误模板，也不把不可更新输入的变化当作可重试项。

1. **类型误用**：要配置 AD 域却声明成只读的 `DATASOURCE::RDS::DBInstance`（不会配置域），或类型名不完整；应为完整 `ALIYUN::RDS::ADInfo`，声明在 `Resources` 下。
2. **输入绑定错位**：逐个属性核对 `Ref` 目标是否为调用方明确绑定的业务参数，其余参数按调用方命名规则核对，并检查下游引用；重点查域账号等业务属性是否误用了流程开关或另一属性的输入；五项输入各自绑定对应取值，核对有无漏绑定或多项共用同一参数。实例 ID 绑定同栈实例或数据源返回的 `DBInstanceId`，不把资源逻辑 ID 字符串当实例 ID，也不手写不一致的值。再核对 `ADDNS` 与 `ADServerIpAddress` 语义未对调：官方定义前者为域名、后者为 AD 服务器所在 IP 地址，对调即为取值错误，按域侧信息纠正后再重试。
3. **参数类型错误**：五项输入均 `String`；为它们声明 `Number`/`Json` 是把其他资源的类型规则套到了本类型。
4. **栈更新涉及域信息改动**：更新失败或改动未按预期生效时，先对照「既有配置变更判定」确认是否改了不允许更新的输入，走官方变更路径核实，不反复提交同一模板重试，也不臆断替换/停机结果。
5. **接入失败或连通性异常**：先用 `DescribeADInfo` 查当前域状态与异常原因（返回字段与官方链接见「既有配置变更判定」第 1 步），再核对域控 IP 与实例是否同 VPC、域名与域账号密码取值。实例侧网络用数据源返回的 `InstanceNetworkType`、`VpcId`、`VSwitchId` 核对，见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)；域控侧 VPC 由域控所在网络确认。本资源 `Fn::GetAtt` 只有 `ADDNS`、`DBInstanceId`，不能用来判断 VPC。仍不通过时按接入自建域文档核对实例支持与网络要求，不先改模板结构。
6. **输出引用报错**：按「依赖与首次配置核对」的返回值边界核对 `Fn::GetAtt`；创建型 `ALIYUN::RDS::DBInstance`、只读 `DATASOURCE::RDS::DBInstance` 与本资源返回集合不同，逐项按官方定义核对，不互相借用。数据源返回集合见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。
7. **密码泄露风险**：密码参数带 `Default`、未设 `NoEcho: true`，或输出/日志回显密码；改为无默认值＋`NoEcho`，输出只取 `ADDNS`、`DBInstanceId` 中所需的信息。
8. **域操作被拒绝**：`InvalidAdUserName`、`InvalidAdIp`、`InvalidAdDomain` 分别对应域账号、域控 IP、域名取值无效，先核对域侧取值与同 VPC；`InvalidOperation.Add`、`InvalidOperation.Remove`（`DeleteADSetting` 为 `InvalidOperation.Invalid`）对应入域/退域顺序与实例当前域状态不符，按上节顺序处理。以上是常见示例，完整错误码与含义见 [ModifyADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-modifyadinfo-sqlserver)、[DeleteADSetting](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-deleteadsetting-sqlserver) 官方文档；不改模板结构反复重试。

## 易错边界

- 把流程开关参数当域账号取值，或把资源逻辑 ID 字符串当实例 ID。
- 跨资源套用输入/输出：`ADAccountName`/`ADPassword` 是 AD 域凭据，不是 `ALIYUN::RDS::Account` 的数据库账号密码；`ADDNS` 是 AD 域名，不是数据源返回的 `ConnectionString`；`DBInstanceId` 只绑定实例 ID，不借用创建型专属属性；返回属性按各类型官方集合核对。
- 已接入域后直接改模板里的域控/域名/账号/密码/实例 ID，误以为可原地更新。
- 据「允许更新为否」断言必然替换、重建或停机；或把「加入/退出域需重启 Windows 操作系统」当成资源栈必然替换、重建实例的结论。
- 把 `ModifyADInfo` 中可选的域字段当成本资源可省略的必填项，或反过来把本资源必填当成 API 必填。
- 用本资源或数据源的返回值当作现网域配置的查询结果，或只凭资源栈更新成功就认定域已切换；现网域配置以 `DescribeADInfo` 复核为准。
- 忽略接入前提（共享型规格、Serverless 计费、非主账号操作）或 AD 自建域账号的 SLA 说明。
- 输出域密码，或借用其他 RDS 类型的返回属性。
