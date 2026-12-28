# 变更 AnalyticDB 账号配置与换集群迁移

变更存量账号时先查更新矩阵。只改指定属性，替换或迁移前备份授权与连接配置。新建账号见[创建数据库账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)，集群依赖见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。

## 更新矩阵与替换语义

- 数仓版 `ALIYUN::ADB::Account`：仅 `AccountPassword` 可原地更新。`AccountName`、`DBClusterId`、`AccountType`、`AccountDescription` 不可原地更新（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 湖仓版 `ALIYUN::ADBLake::Account`：`AccountPassword`、`AccountDescription`、`RamUser` 可原地更新。`AccountName`、`AccountType`、`DBClusterId`、`Engine` 不可原地更新（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。

- `UpdateAllowed: false` 只说明该属性不支持原地更新。ROS [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 的 `ReplacementOption` 默认为 `Disabled`，不会自动替换。显式设置为 `Enabled` 才允许替换更新，能原地修改的仍优先原地修改。该选项属于更新栈请求，不写入账号的 `Properties`。
- 如果实际执行替换，ROS 会先删除旧资源再创建新资源，物理 ID 会变化。同名重建也要准备授权与连接恢复清单。

## 最小差异更新与逐项核对

- 先按目标版本核对允许更新的字段（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。不支持原地更新时，说明替换与并行迁移的影响，确认后再执行。
- 保留逻辑 ID、`Type`、`Condition`、未指定属性及其他资源、参数、输出、条件和元数据。保持原键序、格式和 `Ref` 表达式。新增输入绑定时只添加必要参数并改绑目标属性，原参数即使未引用也保留。
- 逐项比对原模板的 `Resources`、`Parameters`、`Outputs`、`Conditions` 和目标 `Properties`，恢复请求范围外的改动。
- 密码轮转后同步应用、作业和 BI 连接。湖仓版修改描述不影响登录身份，换绑 `RamUser` 后验证新用户的登录和授权。改名会改变登录身份，按替换处理下游引用。

## 授权与连接恢复清单

- 账号资源属性里没有数据库级授权项，普通账号授权本就手动授予（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）；不能依赖账号资源恢复原有数据库授权，重建后须逐库核实并补齐。
- 替换或换集群前先导出恢复清单：账号名与 `AccountType`、密码来源参数、每个账号在各数据库上的授权、使用这些账号的应用/作业/BI 连接配置、湖仓版 `RamUser` 绑定关系；割接后由谁重新授权、怎么验证登录与读写，也要一并定下来。
- 账号资源只创建登录账号，不搬数据库、表数据或授权。换集群时新集群须已存在、形态与账号资源匹配且数据就绪后再切账号；跨形态迁移（数仓版↔湖仓版）还须改用匹配的资源类型。新集群上的账号与授权按新建流程重做，不存在「同名账号自动继承」；数据同步与割接方案不在本页范围，需另行规划。

## 两条路径怎么选

- **显式启用替换更新**。仅在确认目标账号支持替换、预览变更范围并获准中断业务后考虑。先核实能否按原名重建、密码与授权能否复原，再安排停机窗口。若替换不可用或影响不明，保留原账号，评估并行迁移。
- **先并行新建再切换、后下线旧账号**：用新的逻辑 ID 和新账号名（换集群时 `DBClusterId` 指向新集群）声明新账号资源，旧账号资源先保留；验证新账号可登录、授权补齐、业务连接切换成功后，再从模板移除旧账号资源完成下线。适合不能中断的存量业务；代价是过渡期两个账号并存，两份凭据与授权都要维护。保留的旧账号就是回滚位，切换验证完成前不要下线。
- 同集群并行迁移须换账号名（见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)）并同步更新连接用户名和密码，普通账号会临时占用两个配额。每集群仅一个 `Super`，`Normal` 改 `Super` 前先确认现有高权限账号归属与下线条件，再评估替换。换集群时可沿用账号名，只改集群地址与凭据。

## 动手前易漏项

- 替换或改逻辑 ID 后核对所有 `Fn::GetAtt` 引用。湖仓版仅返回 `AccountName`，数仓版还可取 `DBClusterId`、`AccountType`。
- 新建时按[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)处理输入，密码参数用 `NoEcho: true`。修改既有模板时保留未指定的可选项。

## 未核实行为的查证口径

查 [ROS 文档](https://help.aliyun.com/zh/ros/)的更新栈、资源通用属性及目标资源 `GetResourceType`，结合 AnalyticDB 账号管理文档在非生产集群验证替换、失败回滚、`DeletionPolicy`、同名重建和授权保留。确认删除对现有连接与授权的影响前，按旧账号可能随时不可用安排切换与回退。
