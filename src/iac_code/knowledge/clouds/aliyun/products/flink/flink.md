# 实时计算Flink版

实时计算Flink版（Alibaba Cloud Realtime Compute for Apache Flink，Powered by Ververica）是阿里云基于 Apache Flink 构建的企业级、高性能实时大数据处理系统，提供端到端亚秒级实时数据分析能力，并通过标准 SQL 降低实时作业开发门槛。产品定位见[官方产品概述](https://help.aliyun.com/zh/flink/realtime-flink/product-overview/what-is-alibaba-cloud-realtime-compute-for-apache-flink)。本页是 ROS 编排入口，只保留选型与关键判断；字段约束与操作决策见对应专题和官方资源 schema。

## 资源选型与依赖

- `ALIYUN::Flink::Instance`：新建 Flink 实例（工作空间），承载项目空间与作业运行环境。需要新的工作空间时采用；依赖调用方提供网络与存储输入：`VpcId`（VPC ID）、`VSwitchIds`（交换机 ID 列表）、`ZoneId`（可用区 ID）、`Bucket`（OSS Bucket 名称）。付费与规格决策见[创建实例与工作空间](knowledge://clouds/aliyun/products/flink/create-instance.md)。
- `ALIYUN::Flink::Namespace`：在实例内新建项目空间。实例已存在、只缺项目空间时采用；必填 `InstanceId` 指向所属实例：同栈创建时引用 Instance 的输出属性 `InstanceId`，复用存量实例时由参数传入。依赖写法与命名约束见[在实例内创建项目空间](knowledge://clouds/aliyun/products/flink/create-namespace.md)。
- `ALIYUN::Flink::Member`：为既有工作空间的项目空间新增成员并授予角色。工作空间与项目空间均已存在、只需授权时采用；本资源不创建实例或项目空间。角色枚举与输入来源见[为项目空间添加成员](knowledge://clouds/aliyun/products/flink/add-member.md)。

三层依赖方向为 Instance → Namespace → Member。确需多层时按该顺序组合，下层引用上层已声明资源的输出属性。

## 复用还是同栈创建

- 需要新的独立工作空间时才声明 `Instance`；已有实例时，`Namespace` 只引用既有 `InstanceId`，不要重建实例。
- 工作空间与项目空间均已存在、只需成员授权时，只声明 `Member`，由调用方传入 `Workspace` 与 `Namespace`，不要为体现依赖补建上层资源。
- 同栈创建多层资源时，按 `Instance` → `Namespace` → `Member` 顺序引用上层输出属性，避免额外 `DependsOn`。

## 关键约束

- `ChargeType` 区分大小写：`POST` 为按量付费，`PRE` 为包年包月；配置为 `PRE` 时 `Duration` 与 `ResourceSpec` 必填，完整合法取值与周期组合见[创建实例与工作空间](knowledge://clouds/aliyun/products/flink/create-instance.md)。
- `InstanceName` 与 `ALIYUN::Flink::Namespace` 资源的 `Namespace` 共用命名规则 `^[a-z][a-z0-9-]{1,60}`：小写字母开头，总长 2–61，仅含小写字母、数字与连字符。
- `VSwitchIds` 是列表而非单个字符串；`ResourceSpec` 是配置对象（map），子字段以官方资源 schema 为准。
- `Fn::GetAtt` 属性按资源区分：Instance 为 `InstanceId`、`OrderId`、`WorkspaceId`，Namespace 为 `InstanceId`、`Namespace`，Member 为 `MemberInfo`；不要用 API/SDK 响应字段推断 ROS 属性。
- Member 的 `Role` 仅接受大写枚举 `EDITOR`、`OWNER`、`VIEWER`；`Member` 为单个用户 ID，新增多个成员需分别声明资源。

## 相关导航

- [ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：常用资源（`ALIYUN::ECS::VPC`、`ALIYUN::ECS::VSwitch` 等）、条件部署、资源引用与 `DependsOn`、常用函数与 Outputs 规范。
- [模板参数](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`、`Label`、`NoEcho` 与参数分组。
- [OSS Bucket](knowledge://clouds/aliyun/products/oss/oss.md)：`ALIYUN::OSS::Bucket`，对应 Instance 的 `Bucket` 存储输入。

## 官方来源

- 产品概述：https://help.aliyun.com/zh/flink/realtime-flink/product-overview/what-is-alibaba-cloud-realtime-compute-for-apache-flink
- `ALIYUN::Flink::Instance`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770
- `ALIYUN::Flink::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593
- `ALIYUN::Flink::Member`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-member
