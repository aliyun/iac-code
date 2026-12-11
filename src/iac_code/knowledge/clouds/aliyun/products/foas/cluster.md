# 创建实时计算集群

`ALIYUN::FOAS::Cluster` 声明由本栈管理的实时计算集群，供 `DeployType: cell` 的项目绑定。字段与输出依据官方 ROS 资源定义。

## 何时采用

- 业务需要本栈管理集群生命周期、规格或资源隔离时，先创建集群，再创建绑定该集群的项目；项目决策见[创建实时计算项目](knowledge://clouds/aliyun/products/foas/project.md)。
- 项目使用共享集群时不需要本资源；按 `DeployType: public` 规划项目，并核对共享集群订单条件。
- 已有集群可满足需求时，应复用其集群 ID，不要为了取得 ID 重复创建集群。

## 依赖与配置决策

- **集群标识与描述**：`ClusterName` 必填，官方 `AllowedPattern` 为 `^[a-z][a-z0-9_]{2,63}$`，即以小写英文字母开头，仅含小写英文字母、数字、下划线，长度 3–64；`Description` 必填且长度至少 1。Project 的 `Description` 是可选字段，两者不能混用。
- **存储与网络**：`OssBucket` 必填，取值为调用方可用的 OSS Bucket 名称，长度至少 1；该资源不创建 Bucket，需要新建时应另行声明对应 OSS 资源，不要把 OSS 资源逻辑 ID 当作 Bucket 名称。`VSwitchId` 必填，取值为交换机 ID，长度至少 1；该资源不创建交换机，网络与可用区规划应预先完成。
- **订单**：`Order` 与 `OrderId` 均为可选，最多指定其一。官方建议优先使用 `OrderId`；`Order` 为 map 型订单详情，官方不建议使用，且要求授予 `AliyunBSSFullAccess` 策略。`Order` 内部子字段与授权对象未在本文资料中展开，需要时查询官方资源 schema，不要按 API/SDK 参数推断 ROS 层级。

## 同栈创建与复用选择

- 同一模板创建集群并让项目使用时，项目 `Properties.ClusterId` 使用最短引用片段 `{"Fn::GetAtt": ["<ClusterLogicalId>", "ClusterId"]}`，形成隐式依赖并保证创建顺序。
- 复用已有集群时，由调用方通过参数传入集群 ID，项目直接写入 `ClusterId`；此时没有同栈依赖，应自行确认集群存在且可用。

## 容易踩什么坑

- `Order` 与 `OrderId` 同时出现违反互斥约束；没有明确订单要求时不要主动补齐。
- `OrderId` 既是 Cluster 可选属性，也是合法输出属性。引用输出时仍必须写成对 Cluster 资源的 `Fn::GetAtt`，不能把输入属性值与输出值混用。
- `Fn::GetAtt` 只能取官方列出的 Cluster 输出：`ClusterId`、`EngineVersions`、`MasterInstanceInfos`、`OrderId`、`SecurityGroupId`、`SlaveInstanceInfos`、`State`、`VSwitchIds`。
- `OssBucket` 与 `VSwitchId` 是外部依赖标识；模板未声明对应 OSS 或 VPC 资源时，FOAS 资源不会因此创建或校验这些外部资源。

## 来源

- [`ALIYUN::FOAS::Cluster` 官方 ROS 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-foas-cluster#concept-2363380)
