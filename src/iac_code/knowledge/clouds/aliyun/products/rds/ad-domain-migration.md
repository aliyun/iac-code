# 迁移 AD 域配置并保护既有域配置

返回：[阿里云 RDS 产品指南](knowledge://clouds/aliyun/products/rds/rds.md)。本页只写把源实例 AD 域配置迁到另一台已有域配置实例时的目标保护与分流；五项必填输入、接入前提、密码 `NoEcho`、同 VPC 约束与首次/变更细节见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)，实例级状态、锁定与网络查询见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)，本页不重复。 [ADInfo 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-rds-adinfo)

## 何时采用与前提

- **适用**：源 RDS SQL Server 实例已接入自建 AD 域，要把域名、域控 IP、域账号等域配置迁到另一台 SQL Server 实例；目标可能未配置，也可能已有由控制台、其他栈或本栈维护的域配置。
- **不适用**：仅改写模板草稿不属迁移，按主入口「既有 RDS SQL Server 实例接入 AD 域」；首次接入、既有实例域变更与故障排查读 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)。
- **源/目标分开绑定**：源实例 ID 与目标实例 ID 是两个独立绑定，各自用调用方明确给出的参数或对应只读查询返回值，不共用参数、输出或逻辑 ID；`ALIYUN::RDS::ADInfo` 的 `DBInstanceId` 绑目标实例，不绑源实例，也不把资源逻辑 ID 当实例 ID。
- **源侧取值**：期望迁移的实例 ID、域账号、域名、域控 IP 与域密码从域侧记录、既有模板或调用方明确绑定核对；密码只作输入，不用回读一致性判定。
- **目标先可操作**：目标实例存在且为 SQL Server，满足接入前提（规格、计费、主账号）与同 VPC 约束；实例状态、锁定与网络字段核对见 [引用既有 RDS 实例并输出属性](knowledge://clouds/aliyun/products/rds/existing-instance-query.md)。含源实例处置、释放保护、计费或灾备核对的，先按 [配置迁移前的查询分流与查阅顺序](knowledge://clouds/aliyun/products/rds/migration-query-routing.md) 分流。
- **声明不等于导入或接管**：ADInfo 声明只按五项输入在目标实例执行域配置，不读取源实例域配置，也不把目标既有域配置「导入」本栈或纳管其生命周期；本资源返回值仅 `ADDNS`、`DBInstanceId`，不能还原现网域配置。
- **不可更新输入不是切换手段**：官方定义五项输入均不允许更新；迁移中改绑 `DBInstanceId`、`ADDNS`、`ADAccountName`、`ADServerIpAddress` 或 `ADPassword` 都是更换绑定对象，不构成把目标既有域配置原地切换到新域。
- **范围**：本页只处理域配置迁移决策；数据搬迁、业务切换按官方 RDS 方案，源实例处置见 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md)。

## 先核实目标域状态与归属

迁移前先取目标侧证据，按**归属 → 域状态 → 域信息一致性**逐项核实，全部清楚后才进入分流：

1. **取目标域现状**：用 [DescribeADInfo](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-describeadinfo-sqlserver)（必填 `DBInstanceId`、`RegionId`，返回示例含 `ADStatus`、`ADDNS`、`ADServerIpAddress`、`UserName`、`AbnormalReason`，完整返回定义见该文档）核实目标当前域配置，控制台路径见接入自建域文档。`DATASOURCE::RDS::DBInstance` 官方返回属性无域字段，ADInfo 的 `Fn::GetAtt` 也不能查询域，两者不能替代。
2. **归属**：目标当前域配置由谁维护——本栈 ADInfo 资源、其他栈，还是控制台/API 栈外操作，对照本栈模板、栈资源清单与 `DescribeADInfo` 结果判定；域状态相同不能证明归本栈。归属不明先暂停声明与变更，核实维护方，不默认可接管。
3. **域状态**：按 `ADStatus` 与 `AbnormalReason` 官方定义确认目标是否已入域及有无异常；异常或待确认状态先复查并处理，不当作最终可迁移或可覆盖的配置。
4. **域信息一致性**：源实例同样用 `DescribeADInfo` 记录基线，将待迁 `ADDNS`、`ADServerIpAddress` 与 `UserName`（域账号）逐项比对，取值不同不得默认等价。摘录返回示例未列域密码，凭据一致性不据回读判定，以域侧记录与接入验证为准。
5. **迁移期源端不动**：核对期间不在源实例改域、退域或轮换域账号密码，保留源端基线供复核。

域查询通道不可用、结果存疑或与栈清单冲突时，先经控制台或官方接口复核；仍取不到就归入「归属或状态不明」，不默认目标未配置、不先新建声明。

## 目标域配置分流

| 目标侧现状 | 判据 | 处置 | 禁止路径 |
| --- | --- | --- | --- |
| 未配置 | `DescribeADInfo` 核实目标未入域，且已排除查询不可用、结果存疑与异常待复查；本栈无既有声明 | 按五项必填新建 `ALIYUN::RDS::ADInfo` 声明绑目标实例，接入前提、输入绑定、密码 `NoEcho` 与同 VPC 核对见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md) | 把新声明当导入或接管；未核实缺失就新建 |
| 已配置且域信息一致 | 目标已入域，`ADDNS`、`ADServerIpAddress`、`UserName` 与待迁配置逐项一致 | 不重复声明 ADInfo，保留既有域配置；下游需实例 ID 或域名时改绑目标实例参数或经核实的现状来源，资源、输出与下游同处有效分支 | 重复声明「补齐资源」或「重新落一次」；改绑不可更新输入触发更新 |
| 已配置且域信息不一致 | 目标已入域，但域名、域控 IP 或域账号任一不同 | 不承诺原地改配：默认保持既有配置不动，先核实归属、维护方与业务影响，转经核实的官方变更路径（`ModifyADInfo`、`DeleteADSetting`，先后顺序、可选字段与重启提示见 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md)） | 承诺原地改配；改绑五项不可更新输入「切换」；新建声明覆盖既有域 |
| 归属或状态不明 | 域状态或归属读不到，或 `ADStatus` 异常待复查 | 暂停声明与变更：刷新或经控制台复核，确认后回到上三行；不默认缺失或可接管 | 在不明状态下新建、改绑或执行域变更 |

补充判据：

- 重复声明规避：本栈已有绑定同一目标实例的 ADInfo 资源且绑定值一致时不再新增第二条；其他栈或栈外已维护同一目标域配置时，不在本栈再声明去接管。确要纳管既有资源须走 ROS 资源导入流程并与更改集结合，可导入类型以官方清单为准，未列出或未核实前不默认支持。 [资源导入概述](https://help.aliyun.com/zh/ros/user-guide/overview-6) · [支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)
- 一致分支不声明后，原读该资源 `Fn::GetAtt` 的输出与下游引用失效，改绑目标实例 ID 参数和经核实的域名来源，并与被引用对象同处有效分支。
- 不一致分支如业务确认改用其他目标实例，按「未配置」分支重新核实新目标，不把原声明改绑了事。
- ROS 五项输入不可更新只说明本资源不能原地改配，不断言替换、重建、停机或云端结果；域变更后果与执行方式按官方域文档核实。

## 不能推断的结论

- **声明不等于导入或接管**：新建 ADInfo 只执行域配置动作，不读回既有配置，不证明目标既有域配置归本栈管理。
- **移除声明不等于解域**：模板删除或条件停用 ADInfo 声明，不证明目标退出域或既有域配置被清除；栈内资源删除的云端后果按 ROS 栈更新语义与该资源官方定义核实，不据模板增删推断。确需解域是独立变更，先确认业务影响，再走 [DeleteADSetting](https://help.aliyun.com/zh/rds/apsaradb-rds-for-sql-server/api-rds-2014-08-15-deleteadsetting-sqlserver) 等经核实的官方路径。
- **只读信息不等于迁移完成**：`DescribeADInfo` 结果、模板声明与 `Fn::GetAtt` 输出都不证明数据已迁移、业务可用或目标域配置符合预期，完成后须复核。

## 迁移前后核对项

迁移前：

1. 源、目标实例 ID 分别明确绑定，参数名与下游引用不串用；`Properties` 用 ADInfo 官方属性名，不借用数据源、数据库账号或授权资源的输入。
2. 源端域基线已记录（域名、域控 IP、域账号、域状态与异常原因），迁移期未改动。
3. 目标域状态与归属已由绑定目标实例的 `DescribeADInfo` 或控制台核实；每个待迁目标已归入分流之一，栈外配置的维护方已确认。
4. 一致分支未重复声明；不一致分支未改绑五项不可更新输入、未新建覆盖、未执行域变更；不明分支已暂停并留复核记录。
5. 域密码参数无 `Default` 且设 `NoEcho: true`，输出与日志不回显密码；新建声明的资源、输出与下游同处有效分支。

迁移后：

6. 重查目标 `DescribeADInfo`，核对 `ADDNS`、`ADServerIpAddress`、`UserName`、`ADStatus` 与 `AbnormalReason` 是否反映预期且无异常；不用声明、输出或栈更新成功代替复核。移除源或目标声明后如需确认是否仍在域中，也以该查询为准。
7. 栈外既有域配置未被覆盖、清除或解域；确需变更的按官方路径执行并记录结果与复核证据。
8. 源端域配置未被改写；源实例能否释放另按 [配置迁移后的源实例处置](knowledge://clouds/aliyun/products/rds/migration-disposal.md) 决策，输出引用分流：ADInfo 返回用 `Fn::GetAtt`，不用 `Ref`、输入参数或逻辑 ID 顶替。

## 易错边界

- 把新声明当导入、接管或「补齐资源」；因五项输入不可更新就改绑实例 ID、域账号等字段当原地切换；把移除或条件停用声明当解域。
- 用 ADInfo 返回值或 ROS 数据源判目标域状态；源/目标共用参数或查询；密码无法回读就判一致或不一致。
- 一致仍重复声明，不一致新建覆盖、先移除再重加，或归属/状态不明默认缺失就新建。
- 报输入参数或返回属性错误时，按 [AD 域配置与变更排查](knowledge://clouds/aliyun/products/rds/ad-domain-config.md) 的排查顺序核对调用方明确绑定、参数命名与下游引用，并分清创建型资源与只读数据源各自支持的返回集合。
