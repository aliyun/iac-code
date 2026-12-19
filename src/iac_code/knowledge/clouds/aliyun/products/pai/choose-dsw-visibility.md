# 选择 PAI-DSW 工作空间内可见性

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

`Accessibility` 是 `ALIYUN::PaiDswApi::Instance` 的可选属性，表示实例在工作空间内是否他人可见（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)）。它只刻画工作空间内的协作可见范围，不是公网开放开关，也不授予或改变角色权限。实例创建与其余配置见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。

## 两值判别

已核实取值为 `PUBLIC` 与 `PRIVATE`（官方 `AllowedValues`）。先确认实例归属的工作空间及成员范围，再按“希望该工作空间内哪些成员看到这台开发机”选值；这不是“是否要对外发布服务”的开关：

- `PRIVATE`：工作空间内自己及管理员可见。个人实验、草稿开发机，或明确只要求自己与工作空间管理员看到实例时选用。
- `PUBLIC`：工作空间所有用户可见。需要工作空间内普通成员也能看到实例的共享场景选用。

这里的“自己”“管理员”“所有用户”都指实例归属工作空间内的成员，不是账号下全部用户，也不是公网访客。业务未明确要求共享或私有可见性时不主动添加该属性；若省略该字段会影响协作范围，先确认业务要求并显式设置已核实取值。未设置时的行为见下文默认值边界。

## 误选后果

- 个人开发机误设 `PUBLIC`：可见范围从“自己及管理员”扩大到工作空间所有用户，个人实验环境被全员看到。
- 设 `PRIVATE` 后误以为普通协作者可见：`PRIVATE` 下普通工作空间用户看不到实例；需要普通成员可见时应选 `PUBLIC`。
- 把 `PRIVATE` 理解为“仅自己可见”也不准确：管理员仍在可见范围内。

## PUBLIC 的边界

- `PUBLIC` 的“公开”限定在工作空间所有用户范围内，不等于公网开放；不能据此推断实例访问入口对互联网可达。`Accessibility` 不表达网络可达性；实例访问入口是否公网可达属于网络与访问入口的服务行为，当前官方摘录未给出判定依据，需要确认时查[PAI 官方文档](https://help.aliyun.com/zh/pai/)，不要从 `Accessibility` 取值或 `UserVpc` 配置推断公网开放。
- 该属性不表达角色授权：不要从 `PUBLIC` 或 `PRIVATE` 推断成员角色、权限变化或授权结果，也不要用它替代工作空间成员授权；成员角色与权限管理查[PAI 官方文档](https://help.aliyun.com/zh/pai/)，本组页面不推断授权规则。
- 需要确认“自己及管理员”“所有用户”具体覆盖哪些成员时，查工作空间成员与管理员名单，不要从 `Accessibility` 取值反推：同栈创建的工作空间可读 `ALIYUN::PAI::Workspace` 的 `AdminNames`（管理员账户名称列表）与 `Users`（用户列表）输出（[工作空间资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)）；栈外工作空间按[PAI 官方文档](https://help.aliyun.com/zh/pai/)的工作空间成员管理查询。名单只说明协作对象，`Accessibility` 不会改变名单、角色或授权。
- 可见范围以实例归属的工作空间为边界；`WorkspaceId` 的选择与更新限制见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。未指定 `WorkspaceId` 时的归属行为不能从可见性取值推断，不要虚构默认工作空间。

## 默认值与后续调整

- 官方资源页与属性摘要未给出未设置 `Accessibility` 时的默认值；证据不足，保持未知，不要推断默认 `PRIVATE` 或 `PUBLIC`，也不要借用其他 PAI API 的默认值。需要确认时查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)或实际查询结果。
- 该属性允许更新，创建后可经栈更新创建资源调整可见性，不必重建实例；调整前确认对协作范围的影响。
- 回读实际取值：同栈创建的实例读创建资源的 `Accessibility` 输出；栈外已有实例用 `DATASOURCE::PaiDswApi::Instance` 查询并读其 `Accessibility` 输出，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。数据源读取的是查询时点值，刷新时机由 `RefreshOptions` 决定。不要按实例用途或名称推断可见性。

## 容易踩的坑

- 把 `PUBLIC` 当公网开放或角色授权，或把 `PRIVATE` 当“仅自己可见”。
- 把成员加入工作空间当作开发机已可见或已授权；成员登记核对与分层排查见[排查成员加入后看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)。
- 推断未设置时的默认值；官方资料未给出，保持未知。
- 试图用数据源修改可见性：数据源只读，`RefreshOptions` 只控制查询刷新时机；可见性调整属于创建资源的属性更新。
- 把 `Accessibility` 写成数据源输入：数据源必填输入只有 `InstanceId`，可见性只能在创建资源上配置。
