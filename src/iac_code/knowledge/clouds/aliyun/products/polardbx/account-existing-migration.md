# PolarDB-X 既有账号配置迁移与旧账号保护

本页面向 PolarDB-X 1.0（DRDS）实例级账号已由控制台、自动化流程或其他栈创建，想把 `Password`、`Description`、`DbPrivileges` 迁入 `ALIYUN::DRDS::Account` 模板持续管理的用户。先区分**仅引用账号名、同名新建、真正接管**；未核实接管能力、凭据与授权一致性前，保留旧账号、原凭据来源和原访问路径，不承诺无损迁移。产品入口见 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)；本栈已创建账号的常规更新判定见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。

依据 [`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)：该类型用于创建实例级账号；`DrdsAccountName`、`InstanceId`、`DbPrivileges` 列表及子项 `DbName` 的“允许更新”为“否”，`Password`、`Description` 与子项 `Privilege` 为“是”。该正文未提供接管或导入既有账号的说明。

## 何时采用

- 既有账号仍在使用，调用方或建库资源只需要账号名：保留原管理方，由调用方传入账号名，不声明 `ALIYUN::DRDS::Account`。
- 既有账号的密码、描述或库授权目前由控制台、自动化流程或其他栈维护，希望改为 ROS 模板持续管理：先按本页三分类判定，不把同名资源声明当作接管。
- 账号已经由本栈该资源创建并管理：这不是迁移或接管，直接读[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)逐项核对可更新字段。
- 不适用：账号不存在时按新建处理；只想处理数据库、数据源或建库字段时从[产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)按需选专题。

## 三类路径判定

| 状态 | 是否声明账号资源 | 判定 |
| --- | --- | --- |
| 仅引用既有账号名 | 否 | 模板只把账号名传给需要它的字段，账号生命周期和配置仍由原管理方负责。 |
| 同名新建 | 是 | 模板表达的是官方创建语义，不是导入。官方正文未说明既有同名账号会被导入、接管还是冲突失败；提交前必须核实目标环境行为。 |
| 真正接管 | 视核实结果 | 需要已核实的导入/接管能力或等效迁移流程，并完成凭据、授权与下游引用核对。只修改模板属性不构成接管证据。 |

三分类命中即止：仅引用→不声明本资源，无需再读其余账号专题；同名新建→目标环境行为未核实前停手，不反复提交同名新建；真正接管→核实导入/接管能力与凭据、授权、下游引用后才继续。已失败或更新不生效时按[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)的决策顺序先判来源与阶段，再按现象直达单行。

同名新建不等于真正接管的核心原因是：官方资源正文给出创建语义，且账号名、实例与授权库列表不可原地更新；把模板中的授权列表改成旧账号现状，不能证明栈会采用既有账号或同步其权限。官方 `Fn::GetAtt` 未列出 `Password`，不能以“读回密码”验证迁移；`DbPrivileges`、`Description` 等返回属性属于本资源创建的账号，不能反推出外部账号已被接管。

## 迁移前核对与旧账号保护

1. **确认所有权与访问路径**：记录旧账号由控制台还是其他栈管理、哪些应用或下游资源使用它、删除或停用操作由谁执行；不要因本栈模板变化而直接删除外部栈中的账号声明。
2. **建立非密钥基线**：核对实例 ID、账号名、`Description`、`DbPrivileges` 中每项 `DbName` 与 `Privilege`。密码不写入模板、输出或文档；只确认既有凭据来源与轮换方式。
3. **核对资源输入**：本资源必填 `InstanceId`、`DrdsAccountName`、`Password`、`DbPrivileges`，可选 `Description`；`InstanceId` 是 PolarDB-X/DRDS 实例 ID，不是底层 RDS 实例 ID。授权目标库已存在或另行创建，依赖与结构详见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。
4. **核对凭据与授权一致性**：验证新管理路径能登录、目标库授权与旧账号需要一致；不要用 `Host` 返回属性证明账号身份，也不要试图通过 `Fn::GetAtt` 读回密码。
5. **确认可更新边界**：若账号已由本栈管理，`Password`、`Description` 与子项 `Privilege` 可按官方标注更新；账号名、实例、授权库列表与子项 `DbName` 不可原地更新，逐项差异见[账号创建与变更可行性](knowledge://clouds/aliyun/products/polardbx/account-update-decisions.md)。外部账号不会因模板同名而自动获得这些更新语义。
6. **保留回退路径**：切换未完成前保留旧账号、原凭据来源和原访问路径；确认新路径稳定、授权一致且下游引用已切换后，再按旧账号所有者的流程评估下线。

## 操作决策

- **仅需要引用或做配置记录**：保留外部所有权，用参数或跨栈引用传递账号名；模板中不出现 `ALIYUN::DRDS::Account`，也不要把创建资源当作外部账号的配置文档。
- **要同账号名接管**：先查官方账号管理与目标环境能力，确认存在导入/接管或等效流程；未核实前不改用本资源声明，也不删除旧账号。若仍无依据，按[官方资料核对与未决边界](knowledge://clouds/aliyun/products/polardbx/lookup-order-and-retry.md)记录未决点。
- **同名新建或栈更新已失败**：不反复提交，也不删除、禁用旧账号来“腾位”；先按[实例级账号常见故障与配置排查](knowledge://clouds/aliyun/products/polardbx/account-troubleshooting.md)分流模板硬约束与环境未核实项，核实后再定路径。
- **可用新账号切换**：由本栈创建新账号并授权，验证登录与权限后切换应用引用；再协调下线旧账号。该路径可能影响连接、权限或可用性，需按业务窗口验证，不能写成无损迁移。
- **另一个栈已声明同名资源**：避免双栈同时管理。先确定唯一所有权与变更流程；未达成一致前不删除对方资源，也不把本栈模板更新当作自动覆盖。
- **只想修正既有授权**：确认账号实际所有者。若不是本栈资源，不能依靠修改本栈模板的 `DbPrivileges` 生效；按旧账号所有者支持的方式处理或先完成已核实的接管。

## 与相邻资源的关系

- `ALIYUN::DRDS::DrdsDB` 创建数据库，不创建实例级账号；垂直拆分的 `AccountName` 只是引用既有账号名，授权前提见[拆分方式选型](knowledge://clouds/aliyun/products/polardbx/database-sharding.md)；既有垂直拆分库迁入模板前另做逐实例逐库核对，见[既有垂直拆分库迁入前核对](knowledge://clouds/aliyun/products/polardbx/vertical-db-migration-readiness.md)。
- `ALIYUN::DRDS::Account` 的 `DbPrivileges` 子项 `DbName` 指向目标库名；同栈先建库再授权时需显式建立依赖，规则见[创建与查询操作决策](knowledge://clouds/aliyun/products/polardbx/database-operations.md)。
- `DATASOURCE::DRDS::DrdsDB` 只读查询库属性，不提供账号接管或账号配置回填。

## 容易踩什么坑

- 把同名声明 `ALIYUN::DRDS::Account` 当作导入或接管既有账号。
- 把模板授权列表修改成旧账号现状，误以为账号名、实例或授权库列表可原地迁移。
- 在新路径登录、授权、下游引用未验证前删除、禁用或轮换旧账号。
- 两套栈同时声明同一账号，导致权限或密码漂移后互相覆盖。
- 把 `Host` 当账号名或实例 ID，或把返回属性清单中没有 `Password` 误解为密码已同步。
- 将建库资源 `ALIYUN::DRDS::DrdsDB` 的 `AccountName`、`Password` 与本实例级账号资源的字段和更新结论互套。
- 把“官方未提供接管说明”写成“官方确认不可接管”；正确表述是能力未在本资源正文中提供，需查目标环境与官方账号管理资料。
- 把产品层无损升级、数据库迁移能力或在线访问成功当作账号接管证据。

资料：[`ALIYUN::DRDS::Account` 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-account)。返回 [PolarDB-X 产品入口](knowledge://clouds/aliyun/products/polardbx/polardbx.md)。
