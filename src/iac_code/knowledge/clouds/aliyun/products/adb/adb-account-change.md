# 变更 AnalyticDB 账号配置与换集群迁移

本页是 [AnalyticDB MySQL 版产品入口](knowledge://clouds/aliyun/products/adb/adb.md) 的账号变更专题，适用于 `ALIYUN::ADB::Account`（数仓版）与 `ALIYUN::ADBLake::Account`（湖仓版）在存量集群上的配置变更、账号类型调整与换集群迁移。集群和账号已承载业务时用本页：先按更新矩阵判断改动是否触发替换，再做最小差异更新（只改用户点名的属性，其余模板内容原样保留），然后选路径并保住旧账号上的授权与连接；首次建账号不需要本页。新建账号的命名、密码、引擎与配额规则见[创建数据库账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)；集群依赖与输入边界见[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)；湖仓账号已被资源组绑定时，把绑定关系列入影响面，见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)。

## 更新矩阵与替换语义

- 按目标资源类型的允许更新矩阵判断可否原地更新，不要跨版本类比：
  - 数仓版 `ALIYUN::ADB::Account`：仅 `AccountPassword` 允许原地更新；`AccountName`、`DBClusterId`、`AccountType`、`AccountDescription` 变更均触发替换（[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
  - 湖仓版 `ALIYUN::ADBLake::Account`：`AccountPassword`、`AccountDescription`、`RamUser` 允许原地更新；`AccountName`、`AccountType`、`DBClusterId`、`Engine` 变更触发替换（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)）。
  - 同一个「只改描述」的动作在湖仓版可原地更新、在数仓版触发替换，别因描述只是备注就认为无影响。
- 可原地更新的改动直接更新栈，账号实体保留；所改属性的外部引用按下文最小差异更新一并核对。
- 替换不是重命名：ROS 按新属性新建账号并删除旧账号（创建与删除先后未核实，见文末查证口径）。替换以账号实体为单位，账号名不变的改动（如只改 `AccountType`、湖仓版 `Engine` 或数仓版 `AccountDescription`）同样删除重建；账号名变了就是另一个登录身份。旧身份的授权与业务连接不自动迁移，同名重建也一样，一律按需要重新授权准备，不要因名字没变跳过恢复清单。

## 最小差异更新与逐项核对

用户只要求修改账号某一项配置（如轮转密码、改描述、湖仓版换绑 `RamUser`）时，先区分允许变更的字段与必须保留的既有配置——前者决定能否原地更新，后者决定是否保留，不能互相替代——再按原始模板逐项比对，不整页重写。

- 允许变更的字段：只改用户点名的属性表达式或取值。先对照更新矩阵确认该字段是否允许原地更新；点名字段本身落在触发替换的集合时，仍只改这一个字段，但走替换路径与恢复清单，不顺手改其他字段（[湖仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adblake-account)、[数仓版 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-adb-account#concept-0fd0543)）。
- 必须保留的既有配置：目标账号资源的逻辑 ID、`Type`、`Condition` 与未请求属性照抄；湖仓版尤其不得顺手改 `AccountName`、`AccountType`、`DBClusterId`、`Engine`，数仓版同样不能把仅 `AccountPassword` 可原地更新的规则扩大到其他字段。模板中未请求改动的其他资源、参数（包括当前未被引用的参数）、输出、条件与元数据不增、不删、不改名；不重排键序、不规范化格式、不把既有 `Ref` 改写成「等价」表达式，也不补写或删除看似更完整的可选属性。请求方新增输入绑定时，只新增必要参数并把目标属性改绑，原参数与既有输出仍原样保留。
- 交付前以原始模板逐项 diff：对 `Resources`、`Parameters`、`Outputs`、`Conditions` 与目标资源 `Properties` 的键和值逐项比对，确认唯一差异是用户请求的属性；该字段落在目标资源类型的允许更新集合内，未误触替换字段。逻辑 ID、其他属性、参数定义、输出表达式、条件绑定或额外新增项出现差异时，先恢复原状再只重做点名的改动，不把整份模板重写一遍。
- 所改属性的波及引用要一并核对：`AccountPassword` 轮转虽不重建账号，仍须同步所有使用该账号的应用、作业和 BI 连接；`AccountDescription` 不改变登录身份；湖仓版 `RamUser` 换绑只改绑定值，并按新的 RAM 用户链路验证登录与授权。湖仓版 `Fn::GetAtt` 仅返回 `AccountName`，点名改账号名即换登录身份，输出与下游引用按替换语义处理；不能为取 `DBClusterId` 或 `AccountType` 而新增不存在的输出。湖仓账号已被资源组绑定时，同步核对绑定资源的 `AccountName` 引用与 `GroupName` 输出；绑定职责与更新能力见[为 AnalyticDB 湖仓账号绑定资源组](knowledge://clouds/aliyun/products/adb/adb-resource-group-account-binding.md)，不要默认授权或绑定关系随账号替换自动迁移。

## 授权与连接恢复清单

- 账号资源属性里没有数据库级授权项，普通账号授权本就手动授予（[创建数据库账号](https://help.aliyun.com/zh/analyticdb/analyticdb-for-mysql/user-guide/create-database-accounts)）；重建账号不会重建授权，替换完成不等于业务恢复。
- 替换或换集群前先导出恢复清单：账号名与 `AccountType`、密码来源参数、每个账号在各数据库上的授权、使用这些账号的应用/作业/BI 连接配置、湖仓版 `RamUser` 绑定关系、湖仓版资源组绑定关系（如存在）；割接后由谁重新授权、怎么验证登录与读写，也要一并定下来。
- 账号资源只创建登录账号，不搬数据库、表数据或授权。换集群时新集群须已存在、形态与账号资源匹配且数据就绪后再切账号；跨形态迁移（数仓版↔湖仓版）还须改用匹配的资源类型。新集群上的账号与授权按新建流程重做，不存在「同名账号自动继承」；数据同步与割接方案不在本页范围，需另行规划。

## 两条路径怎么选

- **直接改属性触发替换**：一次栈更新完成；代价是替换窗口内旧账号被删除、连接中断、手动授权要全部重做。适合有停机窗口、账号少且授权简单，或测试/预发集群。动手前先确认旧账号能否按原名重建、密码与授权能否复原。
- **先并行新建再切换、后下线旧账号**：用新的逻辑 ID 和新账号名（换集群时 `DBClusterId` 指向新集群）声明新账号资源，旧账号资源先保留；验证新账号可登录、授权补齐、业务连接切换成功后，再从模板移除旧账号资源完成下线。适合不能中断的存量业务；代价是过渡期两个账号并存，两份凭据与授权都要维护。保留的旧账号就是回滚位，切换验证完成前不要下线。
- 并行路径的硬限制：同集群内新账号须换账号名并满足命名与保留名规则（见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)），业务连接除密码外还要改登录用户名，「只改类型/描述」的改动走并行时切换成本按此估算；普通账号配额过渡期双占；`Super` 唯一（见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)），同集群无法并行再造，`Normal` 改 `Super` 只能先确认现有高权限账号归属与能否下线，再安排替换窗口。换集群时两账号分属不同集群，账号名可沿用，连接只需改集群地址与凭据。

## 动手前易漏项

- 栈内引用同步：其他资源或输出若 `Fn::GetAtt` 取该账号属性，替换或改逻辑 ID 后同步更新引用目标，避免下游断链；可用输出清单见[账号专题](knowledge://clouds/aliyun/products/adb/adb-account.md)。
- 更新场景的最小差异保留与逐项比对规则见上文；新建交付的其余边界（不增删未要求字段、密码参数 `NoEcho: true`）同[关联 AnalyticDB 集群与账号依赖](knowledge://clouds/aliyun/products/adb/adb-cluster-binding.md)。集群专题的输入边界针对生成全新模板，修改既有模板时按本页规则保留原有可选项与未点名内容。

## 未核实行为的查证口径

替换时新旧账号的创建与删除先后、更新失败是否回滚并保留旧账号、`DeletionPolicy` 等 ROS 通用属性对该资源类型的实际效果与有无防误删保护、旧账号删除后同名账号能否立即重建、同名重建后原有数据库授权是否随账号名保留、删除账号时已有连接与授权是否立即失效，已核实来源均未覆盖。需要这些结论时查 [ROS 文档](https://help.aliyun.com/zh/ros/) 的更新栈与资源通用属性说明、目标资源 `GetResourceType`，账号删除对连接与授权的影响查 AnalyticDB 账号管理文档，并在非生产集群演练确认；不要臆断先后顺序，也不要把「旧账号可能被保留」当成保护手段，核实前按旧账号随时可能不可用安排切换与回退。

本页只支撑离线判断与核对，不宣称云端替换结果、删除保护或迁移割接已验证。
