# 配置 DataWorks 工作空间成员授权

`ALIYUN::DataWorks::ProjectMember` 适用于基础版及以上。身份、角色查询和删除见[工作空间成员授权能力边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)。空间配置见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)、[选择 DataWorks 工作空间模式](knowledge://clouds/aliyun/products/dataworks/workspace-mode.md)及[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)，资源组绑定见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

## 授权对象与已有成员

仅为既有租户成员配置空间角色。需要新建空间时先查[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。

- 成员身份不存在时，先在账号与租户侧准备成员，再取得其 DataWorks 账号 ID。
- 本栈更新 `RoleCodes` 时只列本栈管理的角色。传 `[]` 撤销本栈授权并保留成员。删除成员资源会连同外部角色一起移除成员。
- 外部成员或归属不明时先查产品侧授权，核实导入能力后再决定纳管。
- 角色编码取自 `ListProjectRoles`，示例仅供参考。

## 必填字段与参数承载

- 三项均必填。`ProjectId` 为 Integer（参数 `Number`），`UserId` 为 String（参数 `String`），`RoleCodes` 为 List（参数 `Json`，用 JSON 数组承载）。创建时须填 1–10 项，更新时可填 0–10 项。外部必填输入用不设 `Default` 表达，不写 `Required` 字段。
- **`RoleCodes` 是复数列表属性**：不要改为单数 `RoleCode`，也不要把参数写成 String。逐个资源核对调用方明确绑定、其余参数命名与下游引用，检查是否误用 Project、Route、ResourceGroupRelation 等另一资源的输入。
- `NoEcho`、`AllowedValues` 等参数元数据仅在调用方明确要求时添加；取值校验须与官方约束一致，避免收窄允许输入。
- 同栈引用时空间 ID 读 `Project` 的 `Id`，不用 `ProjectIdentifier`、显示名、资源组标识或成员授权输出当空间 ID；Project 可写属性不含成员字段，不虚构成员类属性。
- 整份 JSON 仍是 ROS 模板，通用结构与版本键以[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)为准，不换成其他编排服务的模板格式。

## 输出与验收

- `Fn::GetAtt` 可读 `ProjectId`、`RoleCodes`、`UserId`。代表用户 ID 的返回属性是 `UserId`；不直接引用资源逻辑 ID，也不用输入参数回显替代资源返回值。`RoleCodes` 返回当前授权结果，不是角色枚举白名单。
- 仅确需产品侧验收时，先选定一个成员查询入口一次核对 `UserId` 与角色集；栈事件与栈输出不是产品侧成员权限的唯一证据。入口选择、操作权限与边界见[工作空间成员授权能力边界](knowledge://clouds/aliyun/products/dataworks/workspace-member-authorization-boundaries.md)。

- 类型或输出错误时，核对本资源创建与只读查询各自支持的返回属性；不把 Project、Route 的输出名搬到本类型，不把 `Ref` 回显当成员现状。
