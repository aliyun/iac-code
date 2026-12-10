# 创建实时计算项目

`ALIYUN::FOAS::Project` 声明实时计算项目，并通过 `DeployType` 选择独享集群或共享集群部署方式；管理员由 `ManagerIds` 指定。字段与输出依据官方 ROS 资源定义。

## 何时采用

- 需要独享集群隔离资源时，`DeployType` 取 `cell`，并用 `ClusterId` 绑定集群；集群创建决策见[创建实时计算集群](knowledge://clouds/aliyun/products/foas/cluster.md)。
- 使用共享集群时，`DeployType` 取 `public`。官方将 Project 的 `OrderId` 描述为共享集群订单 ID；它与 `ClusterId`、`DeployType` 的条件配套关系未在本文资料中完整给出，需要时查询官方项目 schema。
- 同一模板创建集群并让项目立即使用时，优先绑定集群 `ClusterId` 输出；复用已有集群或使用共享集群时，由调用方提供对应 ID 或订单值。

## 部署与配置决策

- **部署形态**：`DeployType` 必填，官方 `AllowedValues` 为 `cell`（独享集群）与 `public`（共享集群）。
- **集群与订单**：`ClusterId` 可选，长度至少 1，语义为集群 ID；同栈创建时可引用 Cluster 资源输出，复用已有集群时由调用方提供。`OrderId` 可选，长度至少 1，语义为共享集群订单 ID；官方资料未给出其与 `DeployType`、`ClusterId` 的完整条件关系，不要自行补齐或删除。
- **项目基础信息**：`Name` 必填，官方 `AllowedPattern` 为 `^[a-z][a-z0-9_]{2,63}$`；`ManagerIds` 必填，为英文逗号分隔的管理员账号 ID 列表，长度至少 1，不要写成 JSON 数组或 ROS 列表；`Description` 可选，长度至少 1。Cluster 的 `Description` 是必填字段，两者不能混用。

## 复用与同栈创建

- **复用已有集群**：Project 直接填写已有 `ClusterId`，不要重新创建 Cluster，也不要把 Cluster 输出误写成 Project 输入。
- **同栈创建**：先创建 Cluster，再让 Project 的 `ClusterId` 使用 `{"Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"]}`。该引用建立资源依赖；不要为了获取 ID 复制输出值或额外重建集群。

## 输出与校验边界

- Project 的 `Fn::GetAtt` 可用输出仅 `State`。需要暴露项目状态时使用该输出；不要构造 `OrderId`、`ClusterId` 等未列出的 `Fn::GetAtt` 表达式。
- `Ref` 作用于本资源的返回语义未在本文资料中给出；需要时查询官方项目 schema，不要假设它与 `ClusterId` 或项目 ID 等价。

## 容易踩什么坑

- `cell` / `public` 是部署方式取值，不是集群资源名或项目名；`DeployType` 只属于 Project 资源。
- `ManagerIds` 字段名含 `Ids`，但 ROS 类型是逗号分隔 string；写成数组会导致类型错误。
- Project 的 `OrderId` 与 Cluster 的 `OrderId` 语义不同：前者是共享集群订单属性，且 Project 输出中没有 `OrderId`。
- `ClusterId` 与 `OrderId` 在 schema 中均为可选；具体部署模式下的必填条件以官方资源定义为准，不能仅凭语义推断。

## 来源

- [`ALIYUN::FOAS::Project` 官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-project#concept-2363542)
