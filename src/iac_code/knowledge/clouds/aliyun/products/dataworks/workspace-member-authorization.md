# 配置 DataWorks 工作空间成员授权

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。本页处理 `ALIYUN::DataWorks::ProjectMember` 的选型、必填字段、参数映射与输出，适用前提为 DataWorks 基础版及以上；调用方已明确由栈配置并给出命名、类型、条件与输出时，按下方一次决策直达成稿小节。身份边界、产品侧查询、更新与删除语义见[工作空间成员授权能力边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)，仅在对应分支未定、验收或冲突时读取。空间创建与模式见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)与[选择 DataWorks 工作空间模式](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)，既有空间见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)，资源组绑定见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

## 成员授权一次决策

最短路径：先判授权对象，再判输入齐备度；命中即停，不先通读本页、查现值、读能力边界页或额外检索：

1. **是否只为既有租户成员在已存在工作空间配置空间角色？** 是则继续；若还需创建空间，先转[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)；若还需创建 RAM 用户或租户身份，按“成员身份不存在”分支处理，不把本资源当身份创建资源。
2. **成员、空间与角色输入是否齐备（含调用方绑定、命名、输出规则），且调用方明确由栈新建/配置、不涉既有成员纳管？** 是则直达[必填字段与参数承载](#必填字段与参数承载)成稿；无字段缺口、冲突或校验失败时不先查现值、不读边界页或通用 ROS 模板页。
3. **否则按缺口分流**：
   - 成员身份不存在：先在账号与租户侧准备成员，再取得其 DataWorks 账号 ID；不虚构 `UserId`，也不用本资源创建 RAM 用户或租户身份。
   - 已属本栈且要调整角色：不新增第二个声明；按期望完整角色集更新既有声明的 `RoleCodes`。角色诉求或现值不明时先核对再改。
   - 成员已存在、归属外部或归属不明：先用产品侧成员查询确认现状；成员声明不是导入或接管入口，未核实接管/导入能力前不纳管。
   - 所需角色不明确或取值未知：先查 `ListProjectRoles` 返回的角色编码；常见示例不是白名单，不凭印象写角色编码。

字段、参数或输出报错时，先读本页对应小节修正后重校验；只重试修正后的模板，不原样重试或回读未改页面。

## 必填字段与参数承载

- 三项均必填（[官方资源属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-listresourcetypes)）：`ProjectId` 为 Integer（参数 `Number`），`UserId` 为 String（参数 `String`），`RoleCodes` 为 1–10 项的 List（参数 `Json`，用 JSON 数组承载）。外部必填输入用不设 `Default` 表达，不写 `Required` 字段。
- **`RoleCodes` 是复数列表属性**：不要改为单数 `RoleCode`，也不要把参数写成 String。逐个资源核对调用方明确绑定、其余参数命名与下游引用，检查是否误用 Project、Route、ResourceGroupRelation 等另一资源的输入。
- `NoEcho`、`AllowedValues` 等参数元数据仅在调用方明确要求时添加；取值校验须与官方约束一致，避免收窄允许输入。
- 同栈引用时空间 ID 读 `Project` 的 `Id`，不用 `ProjectIdentifier`、显示名、资源组标识或成员授权输出当空间 ID；Project 可写属性不含成员字段，不虚构成员类属性。
- 整份 JSON 仍是 ROS 模板，通用结构与版本键以[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)为准，不换成其他编排服务的模板格式。

## 输出与验收

- `Fn::GetAtt` 可读 `ProjectId`、`RoleCodes`、`UserId`。代表用户 ID 的返回属性是 `UserId`；不直接引用资源逻辑 ID，也不用输入参数回显替代资源返回值。`RoleCodes` 返回当前授权结果，不是角色枚举白名单。
- 仅确需产品侧验收时，先选定一个成员查询入口一次核对 `UserId` 与角色集；栈事件与栈输出不是产品侧成员权限的唯一证据。入口选择、操作权限与边界见[工作空间成员授权能力边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)。

## 易错边界

- 把 `RoleCodes` 写成单数 `RoleCode`、把列表参数当 String，或把 1–10 项数量约束当作唯一取值约束；取值仍须来自 `ListProjectRoles`。
- 未经核实把成员声明当作接管外部已有成员，或假设外部另行添加的角色会被自动回收或保留。
- 试图用更新 Project 属性加人、换模式或授权，忽略除 `Tags` 外不可更新且无成员字段。
- 类型或输出错误时，核对本资源创建与只读查询各自支持的返回属性；不把 Project、Route 的输出名搬到本类型，不把 `Ref` 回显当成员现状。
- 只凭栈输出或事件成功验收，未先确认产品侧成员查询入口并核对成员现状；或把授权成功当作引擎、数据源、调度或资源组绑定完成。
