# 微服务引擎 MSE

微服务引擎 MSE（Microservices Engine）是面向主流开源微服务生态的一站式平台，提供注册配置中心、云原生网关、微服务治理和任务调度能力。注册配置中心原生支持 Nacos、ZooKeeper、Eureka，网关与治理分别覆盖 Ingress/Envoy、Spring Cloud/Dubbo/Sentinel 等生态，详见[什么是微服务引擎 MSE](https://help.aliyun.com/zh/mse/product-overview/what-is-mse)。

本入口聚焦 ROS 的 `ALIYUN::MSE::Cluster` 与 `DATASOURCE::MSE::Clusters`，分别用于注册配置中心集群的创建和列表查询。MSE 的产品能力范围不等于这两种资源的创建范围；网关、治理或任务调度需求应从 [MSE 产品指南](https://help.aliyun.com/zh/mse/)进入对应能力并核对其资源定义。

## 核心选型

### 新建注册配置中心集群

使用 `ALIYUN::MSE::Cluster`。先把引擎、版本系列、引擎版本、规格、节点数、计费和网络作为一组兼容配置核对，不要逐项填值后假定组合可用。必填项、`MseVersion` 的条件要求、网络复用及公网配置见[规划与创建 MSE 集群](knowledge://clouds/aliyun/products/mse/create-cluster.md)。字段定义以 [`ALIYUN::MSE::Cluster` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-mse-cluster#concept-2517296)及目标环境的 `ROS/GetResourceType` 为准。

### 查询或复用集群

使用 `DATASOURCE::MSE::Clusters` 查询已有集群列表，它不会创建集群。如果只是读取同栈 `ALIYUN::MSE::Cluster` 的 `ClusterId`、`AclId` 等自身输出，直接对创建资源使用 `Fn::GetAtt`，无需增加数据源。

别名过滤、多结果、同栈依赖和 `RefreshOptions` 的选择见[查询与复用 MSE 集群](knowledge://clouds/aliyun/products/mse/query-clusters.md)。返回属性以 [`DATASOURCE::MSE::Clusters` 官方资源页](https://help.aliyun.com/zh/ros/developer-reference/datasource-mse-clusters#concept-a900189)为准。

## 关键约束与资源依赖

- **区分网络类型与接入方式：**`NetType` 和 `ConnectionType` 不是同一层配置。公网带宽、EIP、安全组各有生效条件；复用既有网络与同栈创建网络的传值和依赖也不同，具体判断见创建专题。
- **保证同栈查询时序：**数据源引用集群输出可形成隐式依赖；没有属性引用时，在数据源资源上声明 `DependsOn`。仅设置相同别名文本不会建立依赖；只查询外部既有集群时，不要虚构对未声明资源的依赖。
- **按列表消费查询结果：**别名过滤支持模糊匹配，不能保证结果唯一；`ClusterIds` 和 `Clusters` 均为列表。条件化查询及其输出的配合、空结果和旧结果排查见查询专题。

## 定义核实与结论边界

属性名称、类型、嵌套结构和输出应核对精确 ROS 类型的官方 schema，产品语义、地域支持和可用组合还需核对产品文档，不能从其他 API 或 SDK 字段反推。资料只展示部分引擎、版本、规格或版本系列取值时，这些值仅作常见示例，不是完整枚举或校验白名单。

JSON 解析和静态 schema 核对不能证明云端权限、配额、库存、部署结果、查询非空或运行时健康；这些结论需要相应的云端校验或运行证据。
