# ACR 资源引用与输出选择

## 何时采用
- 已有企业实例、VPC、交换机等资源作为输入时，通常声明为参数，并在 ACR 资源属性中引用该参数。
- 同栈新建实例、命名空间等资源作为下游输入时，通过资源返回值传递给其他资源或模板输出。
- 需要读取已有实例信息时，使用 `DATASOURCE::CR::Instance`；不要为了查询而创建实例。

## 名称与身份值
- 企业实例下游引用使用 `InstanceId`，不要用 `InstanceName` 替代身份值。
- 命名空间有两个不同返回值：`Namespace` 是名称，适合填入仓库 `RepoNamespace`；`NamespaceId` 是身份值，适合需要唯一身份的输出或引用。
- 仓库可输出 `RepoId` 作为身份标识；仓库归属仍由实例 ID 和命名空间名称决定。
- 不要把身份值当作名称使用，也不要把名称当作身份值使用。

## 引用方式
- 属性值来自输入参数时使用 `Ref`；属性值来自资源输出时使用 `Fn::GetAtt`，且只能读取已声明资源的合法返回属性。
- 引用同栈命名空间创建仓库时，仓库 `RepoNamespace` 应读取命名空间的 `Namespace` 返回值，而不是 `NamespaceId`。
- 引用已有实例 ID 参数时，可按需使用参数选择器 `ALIYUN::CR::Instance::InstanceId`；引用已有 VPC ID 可用 `ALIYUN::ECS::VPC::VPCId`。交换机选择器官方收录为 `ALIYUN::ECS::VSwitch`（交换机对象，常配 `RegionId`、`ZoneId`），未见 `ALIYUN::ECS::VSwitch::VSwitchId`。见 [CR 资源参数选择器](https://help.aliyun.com/zh/ros/cr-resources) 与 [ECS 资源参数选择器](https://help.aliyun.com/zh/ros/ecs-resources)。

## 易错边界
- 仓库 `RepoNamespace` 误用 `NamespaceId` 是常见错误。
- VPC 绑定引用的实例 ID 应与命名空间、仓库使用的实例 ID 保持一致。
- 已有资源标识不要硬编码为示例值；应通过参数或数据源输出传递，以支持跨环境复用。
