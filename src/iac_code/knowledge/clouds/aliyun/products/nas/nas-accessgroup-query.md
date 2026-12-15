# NAS 权限组配置核实（按名称查询既有权限组）

本页是 [文件存储 NAS 主参考](knowledge://clouds/aliyun/products/nas/nas.md) 的专题，覆盖 `DATASOURCE::NAS::AccessGroup` 按名称只读核实单个既有权限组的用法、刷新条件与改动影响判断。适用于客户端挂载失败或读写异常的故障排查、收紧规则或更换绑定之前；创建或变更权限组与规则的字段约束见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。

## 何时查询而非新建

- 客户端挂载失败或读写权限异常时，需要确认既有权限组的网络类型、规则数量以及被多少挂载点引用，再决定收紧规则、更换挂载点绑定，还是排查他处（网络路由、协议客户端、挂载点状态）。
- 需要在 ROS 模板中读取栈外既有权限组的现状并输出给调用方，而不创建、不修改、不接管其生命周期；本数据源只读取信息，不做任何变更。
- 若结论是需要新增或收紧规则、更换绑定，那属于变更操作：改用 `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule`，规则字段见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)；挂载点换绑（`AccessGroupName` 允许更新）见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)，不要用本查询资源承担变更。

依赖条件：目标权限组已存在且名称准确，名称可从既有挂载点绑定的 `AccessGroupName` 核实；查询还依赖账号权限与查询时刻的云端实际状态。名称拼写错误或对象不存在会导致查询失败，先核对名称、所属地域与账号，再重试。

## 创建与查询类型的选型区分

- `DATASOURCE::NAS::AccessGroup` 按名称查询单个既有权限组；`ALIYUN::NAS::AccessGroup` 创建新权限组并接管其生命周期，创建时必填 `AccessGroupName` 与 `AccessGroupType`，且多项属性创建后不可更新（见访问权限专题）。需求为“只读查询已有对象、不接管生命周期”时选数据源；误用创建类型会把语义变成新建资源，并要求补齐创建必填字段。
- 两者支持的返回属性不同：创建类型 `Fn::GetAtt` 仅返回 `AccessGroupName`；`RuleCount`、`AccessGroupType`、`Description`、`MountTargetCount` 只能从本数据源获取，不能向创建资源索取。`AccessRuleId` 是 `ALIYUN::NAS::AccessRule` 的返回属性，不属于权限组数据源。遇到类型或输出报错，先核对实际声明的资源类型各自支持的属性，不要混用两类资源的输入输出。
- 本数据源 `Properties` 只有 `AccessGroupName` 与 `RefreshOptions`，不要把创建侧字段（如 `AccessGroupType`、`FileSystemType`）搬进查询资源。完整定义见 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup)。
- 查证字段时注意：ROS 资源类型名（含 `::`）不是 API 操作名，不能作为 Action 传给按操作名查询的 API 文档接口；查 ROS 资源字段用官方资源定义页或 ROS 的 `GetResourceType`，查 API 行为用操作名（如访问权限专题引用的 `CreateAccessRule`）。

## 查询输入与刷新策略

- `AccessGroupName`：必填 String，要读取的既有权限组名称；允许更新。它是查询输入而非创建命名：栈外对象用无默认值的 String 参数经 `Ref` 传入，引用承载权限组名称的参数或上游输出；不要误绑其他业务开关或另一资源的输入——开关类参数控制的是 `Condition`，不是查询条件。
- `RefreshOptions`：可选 String，资源栈更新时数据源的刷新策略；允许更新。默认 `Never`：栈更新时从不重新读取，沿用先前结果；`Always`：栈更新时始终重新读取。

参数声明与必填表达：承载权限组名称的外部输入参数声明为 String 且不设 `Default`——创建资源栈时未传值又无默认值即报错，必填性由此保证。ROS 参数属性中的 `Required` 仅影响控制台前端的必填展示，不参与参数验证：写 `Required: true` 不能把带默认值的参数变成必填，也不能替代“无默认值”的声明，不必为表达必填而额外写入。`Description`、`Label` 等是合法的可选参数属性，模板顶层 `Description` 亦为可选说明字段；需求限定只保留必要字段时，参数定义与模板顶层都不主动补齐这些可选字段。参数属性完整清单见 [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

易错点：默认不刷新。权限组在栈外被修改（如增删规则）后，默认 `Never` 下更新栈读到的仍是旧配置，可能依据过期的规则数、类型或引用数误判“配置未变/未生效”。需要最新配置时显式写 `RefreshOptions: Always`；不需要栈更新重读时保持默认即可。

## 返回值与改动影响判断

`Fn::GetAtt` 支持以下返回属性，含义以官方定义为准；影响面用法为操作决策指引：

- `AccessGroupName`、`Description`：回显所查权限组的名称与描述，确认查询对象没有找错。输出名称时用 `Fn::GetAtt` 读取该返回属性，不要用输入参数替代。
- `AccessGroupType`：权限组类型。核对与挂载点网络类型是否匹配（VPC 挂载点须配 `Vpc` 类型权限组，见访问权限专题）；类型与挂载网络不匹配是挂载异常的常见根因，应更换绑定或新建匹配类型的权限组，而不是反复重试挂载。
- `RuleCount`：权限组内规则数量。为 0 或明显少于预期时提示授权规则缺失；它只是计数，不包含规则内容，来源网段、读写模式、用户映射与优先级明细需另行在控制台或对应查询接口核实，字段语义见访问权限专题；数量正常也不能证明某个客户端已被放行。
- `MountTargetCount`：应用此权限组的挂载点数量。收紧规则或换绑前用它评估改动影响面：大于 0 时改动会同时作用于引用它的所有挂载点上的客户端，引用数大时优先新建权限组并逐步更换绑定，而不是直接收紧共享权限组；为 0 说明该权限组未被挂载点引用，客户端异常应先排查实际绑定到挂载点的权限组。

## 排查顺序与局部片段

排查顺序：先按名称查询确认对象存在、类型匹配；名称查不到时核对名称拼写、目标地域与账号后再重试。输入参数报错时，逐项核对查询资源的 `Ref` 绑定是否指向承载权限组名称的那个参数（而非开关或另一资源的输入）、参数类型与所用字段是否为 ROS 支持的参数属性，再核对下游输出引用的是数据源返回属性。随后用 `RuleCount` 与 `MountTargetCount` 评估改动影响面，最后核实规则明细、挂载点状态与网络可达性。相同输入的反复查询不会改变结果；怀疑结果陈旧时先检查 `RefreshOptions` 与栈更新时机，而不是重复查询。

以下为最小局部片段；逻辑 ID、参数名与输出名以需求为准，既有权限组名称经无默认值的 String 参数传入：

```yaml
Resources:
  <权限组查询逻辑ID>:
    Type: DATASOURCE::NAS::AccessGroup
    Properties:
      AccessGroupName: {Ref: <权限组名参数>}
      RefreshOptions: Always  # 仅在需要栈更新时重读最新配置时写入；省略时默认 Never
```

```yaml
Outputs:
  <规则数输出名>:
    Value:
      Fn::GetAtt: [<权限组查询逻辑ID>, RuleCount]
  <挂载点数输出名>:
    Value:
      Fn::GetAtt: [<权限组查询逻辑ID>, MountTargetCount]
```

需要名称、类型或描述时，把输出属性换成 `AccessGroupName`、`AccessGroupType` 或 `Description`。需求要求按条件启用查询时，用 `Fn::Equals` 声明条件，资源与输出写同一个 `Condition`；条件表达式与查询输入无关，不要把 `AccessGroupName` 换成开关参数。

## 易错边界

- 类型、规则数、挂载点数是返回属性，不是查询过滤条件；本数据源按名称查单个组，不做列表筛选。
- 默认 `Never` 不随栈更新重读；依据旧结果判断“配置未生效/已生效”都可能误判，排查场景先确认刷新策略。
- 查询成功只说明读到权限组元数据，模板静态校验通过只证明结构与引用正确，都不能证明客户端授权已在云端生效；客户端可用还取决于规则明细、挂载点状态、网络可达与协议客户端，见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md) 与 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- 把本查询资源加入既有模板时，只增改对应的 `Resources`、`Parameters`、`Outputs` 条目，保留模板原有顶层结构与未涉及字段：`ROSTemplateFormatVersion` 是 ROS 模板必选顶层字段（当前 `2015-09-01`），删除或漏写会导致模板格式校验失败，与数据源自身字段无关。模板结构定义见 [ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)。

## 官方来源

- `DATASOURCE::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-accessgroup
- ROS 模板 Parameters 参数语法（含 `Required` 仅前端展示、`Default` 缺省时必传）：https://help.aliyun.com/zh/ros/user-guide/overview-10
- ROS 模板结构（`ROSTemplateFormatVersion` 必选，当前 `2015-09-01`）：https://help.aliyun.com/zh/ros/user-guide/template-structure
- `ALIYUN::NAS::AccessGroup`（创建类型对照）：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::MountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
