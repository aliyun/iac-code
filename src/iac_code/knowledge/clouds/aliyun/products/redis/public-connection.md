# 申请公网连接地址

相关选型：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 何时采用

`ALIYUN::REDIS::Connection` 用于为**已有实例**申请公网连接地址，不创建实例；创建 Redis/Tair 实例不会自动附带公网地址，需要公网入口时必须显式申请，可用本资源纳入栈管理。适用于外部联调、数据迁移等明确需要公网访问的场景。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)

默认保持内网、用完回收公网地址的结论与主指南「网络配置」一致。来源分组操作见[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)。

## 条件化选型路径

为已有实例选择访问入口（保持内网、复用既有公网或释放重建）时，先按以下顺序给出条件化选择，再核对客户端重连与地址重建成本：

1. **默认保持内网**：仅内网访问即可满足业务、没有明确公网需求（外部联调、数据迁移等）时，不申请公网地址，也不创建本资源；白名单仍收紧到应用服务器网段。
2. **确需公网才申请**：仅当外部联调、数据迁移等明确需要公网访问，且能把来源白名单收紧到必需网段时才申请；来源白名单无法收紧时先解决来源控制，再申请公网。白名单纳管与收紧见[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)。
3. **既有公网地址先复用或重建**：申请前核对实例是否已有同连接类型的公网地址（查询与释放见下文「资源依赖与复用选择」）。没有则直接新申请；已有则本资源不能接管，不释放直接重复申请会因 `NetTypeExists` 失败，按两条分支取舍：
   - **栈外复用**：旧地址仍满足需求、只短期使用、希望避免中断且可接受地址留在栈外时，继续用旧地址，不建本资源。
   - **释放后重建**：需要把地址生命周期纳入栈统一管理，或必须更换前缀、连接类型等不可更新项时，先释放旧地址再用本资源申请，接受一次连接中断并按下文安排客户端切换窗口。
4. **直连待核实**：`Direct` 不是已证实的公网替代——官方资源正文仅列出 `Public`/`Direct` 取值而未解释 `Direct` 的适用条件，GetResourceType 摘要的相关描述也被截断；核实前不选用，公网申请一律取 `Public`（核实入口见下文「创建前必须确定的配置」）。
5. **选定后再核对成本**：仅改 `Port` 原地更新、域名不变，客户端按新端口重连，下游 `ConnectionString` 引用不变；改前缀、换实例或改连接类型须释放重建或另建资源，客户端换连接串并承担一次中断，提前通知客户端并安排配置下发与切换/回退窗口（见下文「可调整项与输出」「变更决策与易错边界」）。

## 资源依赖与复用选择

- 依赖一个已存在的实例：`InstanceId` 必填，指向目标实例。与实例同栈创建时用 `Ref` 引用实例资源，ROS 据此先创建实例、再为其申请地址；复用已有实例时由参数传入实例 ID，须确认实例已存在，否则地址申请会失败。
- 申请到公网地址不等于放开访问：可达性仍受实例安全 IP 白名单控制，须放通联调或迁移来源网段才能连通；来源分组操作见[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)，传输加密建议见主指南「网络配置」。
- 复用与接管：Connection 只能新申请地址，不能接管实例已有的公网地址。实例已存在同连接类型的公网地址（无论此前经控制台、API 还是其他资源栈申请）时，再次创建会因 `NetTypeExists`（指定的网络类型已经存在）失败；纳入栈管理前须先释放旧地址，或继续在栈外复用旧地址。报 `NetTypeExists` 时换前缀或原样重试都绕不过该前提，应回到复用或先释放再申请的取舍，不要反复重建同一资源。[AllocateInstancePublicConnection](https://www.alibabacloud.com/help/zh/redis/developer-reference/api-r-kvstore-2015-01-01-allocateinstancepublicconnection-redis)
- 核对现状：申请前用 `DescribeDBInstanceNetInfo`（请求参数 `InstanceId`）列出实例现有连接地址；响应 `NetInfoItems.InstanceNetInfo[]` 中 `ConnectionString`、`Port` 是地址与端口，`IPType`、`DBInstanceNetType` 标识网络类型（官方示例 `Inner`、`1`，完整取值见官方文档），据此判断公网地址是否已存在。[DescribeDBInstanceNetInfo](https://help.aliyun.com/zh/redis/developer-reference/api-r-kvstore-2015-01-01-describedbinstancenetinfo-redis)
- 释放旧地址：决定重建时，栈外既有公网地址用 `ReleaseInstancePublicConnection`（必填 `InstanceId`、`CurrentConnectionString`）释放；释放会中断该地址上的连接，须与客户端切换窗口一起安排。[ReleaseInstancePublicConnection](https://help.aliyun.com/zh/redis/developer-reference/api-r-kvstore-2015-01-01-releaseinstancepublicconnection-redis)

## 创建前必须确定的配置（不允许更新）

以下必填项、取值范围与更新约束依据[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-connection)：

- `InstanceId`、`ConnectionType`、`ConnectionStringPrefix`：必填，**不允许更新**。创建后不能通过普通更新栈更换关联实例、切换连接类型或修改地址前缀，变更路径见下文「变更决策与易错边界」。
- `ConnectionStringPrefix`：以小写字母开头，仅由小写字母与数字组成，长度 8~40 个字符。生成的公网连接地址格式为 `<前缀>.redis.rds.aliyuncs.com`；前缀确定后不可改，命名时预留业务与环境标识。
- 前缀校验口径存在来源差异：官方 ROS 文档为 8~40 位小写字母与数字；GetResourceType 属性摘要描述长度为 8~64，校验模式为 `^[a-z][a-z0-9-]{7,63}`（允许连字符，摘录不完整）。按官方文档的 8~40 位纯小写字母数字取值可同时满足两者，不据摘要放宽为含连字符或更长前缀；确需其他口径时先查官方资源文档或 ROS `GetResourceType` 的当前 schema，不直接采用摘要口径。
- `ConnectionType`：申请公网地址取 `Public`；官方取值列表另含 `Direct`，但资源正文未解释其适用条件，schema 摘录中「集群实例直连」的描述被截断，不足以据此选型。核实前不选用，也不把 `Direct` 当作 `Public` 的已证实替代；完整定义以官方资源文档或 ROS `GetResourceType` 查询 `ALIYUN::REDIS::Connection` 的当前 schema 为准。

## 输入必填项与参数化约束

- 官方资源正文列出的必填输入为四项：`InstanceId`、`ConnectionType`、`ConnectionStringPrefix`（String）与 `Port`（Integer，参数化用 `Number`），须在资源属性里逐项显式绑定，缺一不可；不要假设某项可省略沿用默认，也不要补写官方未列出的属性。本资源输入均为 String/Integer，没有 Json 类型属性。其他部署模式的条件必选项与完整属性表以官方资源定义或 ROS `GetResourceType` 当前 schema 为准；可运行示例见上述官方资源文档。
- 必填性靠不写 `Default` 保证：创建栈时未传值且无默认值会直接报错。「必填参数／无默认值」只写无 `Default`，不要额外写 `Required: true`——`Required` 只影响控制台必填展示、不参与校验、不能替代无默认值；必填语义已由无 `Default` 完整表达，未明确要求时多写属额外输入。[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- 参数级取值约束（`AllowedValues`、`MinValue`/`MaxValue`、`MinLength`/`MaxLength`、`AllowedPattern`）都是 Parameters 下参数定义内的可选字段，不是纳管前提：属性取值最终由资源 schema 在服务端校验，与[审计日志配置迁移核对](knowledge://clouds/aliyun/products/redis/audit-log-migration.md)的口径一致。未明确要求限制取值时不添加；官方枚举或范围本身不构成添加理由，勿为「对齐官方定义」补写。仅当调用方指定取值限制或业务明确收窄可选范围时，才按官方口径填写：`ConnectionType` 的官方枚举为 `Public`、`Direct`；`Port` 为 1024~65535；前缀按官方文档口径可写 `MinLength: 8`、`MaxLength: 40` 与 `AllowedPattern: ^[a-z][a-z0-9]{7,39}$`（前缀口径的来源差异见上文）。[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- 写了 `AllowedValues` 也不等于选型结论：实际取值仍按上文条件化路径，`Direct` 适用条件未核实前不选用。
- 跨资源套用输入或输出：`SecurityIps`、`SecurityIpGroupName`、`SecurityIpGroupAttribute` 属于 `ALIYUN::REDIS::Whitelist`（见[IP 白名单分组配置条件与排查](knowledge://clouds/aliyun/products/redis/whitelist.md)），`Retention` 属于 `ALIYUN::REDIS::AuditLogConfig`（见[审计日志配置迁移核对](knowledge://clouds/aliyun/products/redis/audit-log-migration.md)），`InstanceIds`（复数）是 `DATASOURCE::REDIS::Instances` 的筛选输入（见[分布式子实例查询条件与漏查排查](knowledge://clouds/aliyun/products/redis/instance-query.md)）；本资源用单个 `InstanceId`（单数），可用输出只有 `ConnectionString`（读取方式见下文「可调整项与输出」）。把另一资源的输入填进本资源，或把它的返回属性套到本资源上，都会让模板校验或取值失败。

## 可调整项与输出

- `Port`：必填，**允许更新**，取值 1024~65535。域名由不可更新的前缀决定，改 `Port` 只换端口、不改域名、不替换资源：客户端按新端口重连，栈输出与下游 `Fn::GetAtt` 读取的 `ConnectionString` 不变。
- 用 `Fn::GetAtt` 读取 `ConnectionString`，获得完整连接地址，供栈输出或下游资源引用；不要用输入参数替代资源返回值。

## 变更决策与易错边界

决策规则：只调整 `Port`→原地更新，连接地址域名不变；改前缀、换关联实例或改连接类型→普通更新栈无法原地完成，按「申请新地址」规划。

- ROS 默认不允许替换更新（`UpdateStack` 的 `ReplacementOption` 默认 `Disabled`），修改上述不可更新属性的更新栈会失败。官方文档同时说明修改更新的优先级高于替换更新：即使开启替换更新，仅变更 `Port` 等允许更新的属性仍按原地修改生效，不会触发删除重建。[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)
- 「申请新地址」两种路径任选：
  - 新建一个 Connection 资源，客户端切换到新连接串后再回收旧地址；适合更换关联实例（新旧实例的地址可并存，便于灰度切换与回退）。同实例改前缀时受上文 `NetTypeExists` 限制，新旧地址不能并存灰度，须先释放旧地址再申请新地址。
  - 显式启用替换更新（控制台更新资源栈时开启，或置 `ReplacementOption=Enabled`），由 ROS 删除旧资源后重建，资源物理 ID 变化，公网地址随之释放并重新申请，期间连接中断。[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- 常见错误：误以为创建实例即自带公网地址；计划「更新栈改前缀」或「把同一个 Connection 指向新实例」并期望原地生效；以为修改不允许更新的属性会自动触发替换——替换更新须显式启用，默认不会发生。

## 生效条件与回收

- 公网地址在资源创建成功后才生成；连接前用 `Fn::GetAtt` 读取 `ConnectionString` 的完整地址，并确认白名单已放行客户端来源地址。
- 排查公网连不通时先核对白名单，再核对地址与端口。
- 联调或迁移结束后，从栈中移除该 Connection 资源以回收公网地址，恢复仅内网访问的安全形态。
