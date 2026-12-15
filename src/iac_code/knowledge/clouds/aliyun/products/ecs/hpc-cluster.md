# HPC 集群的创建与复用

## 何时采用

仿真、科学计算、基因测序等高性能计算负载需要以集群为单位组织 ECS 实例时，用 `ALIYUN::ECS::HpcCluster` 创建 HPC 集群。该资源只声明集群这一管理对象（属性仅 `Name`、`Description`），本身不提供算力；计算实例另行选型创建（档位见[实例规格推荐策略](knowledge://clouds/aliyun/products/ecs/sizing.md)中的高性能计算场景），实例通过自身的 `HpcClusterId` 属性关联到集群。资源定义见[ALIYUN::ECS::HpcCluster](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-hpccluster)。

## 命名与描述约束

以下约束已核对官方资源定义：

- `Name`（必填，允许更新）：长度 2~128 个英文或中文字符，必须以大写或小写字母或中文开头，不能以 `http://` 或 `https://` 开头，可以包含数字、下划线（_）、连字符（-）。
- `Description`（可选，允许更新）：长度 2~256 个英文或中文字符，不能以 `http://` 或 `https://` 开头。

以数字开头或带 `http(s)://` 前缀的名称会校验失败，排查创建报错时先核对这两条规则。

## 实例入簇：复用已有集群还是同栈创建

`ALIYUN::ECS::Instance` 的 `HpcClusterId`（可选）指定实例所属的 HPC 集群 ID；该属性**不允许更新**，实例归属集群在创建时确定，之后更换集群不能靠更新属性完成，需要重建实例。见[ALIYUN::ECS::Instance 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-instance)。

- **同栈创建**：集群随环境同建同删、与实例在同一模板声明时，实例的 `HpcClusterId` 引用集群资源的返回属性，由 ROS 处理创建顺序，形成显式依赖。最小局部片段：

  ```json
  "HpcClusterId": {"Fn::GetAtt": ["<集群资源逻辑 ID>", "HpcClusterId"]}
  ```

- **复用已有集群**：已有集群承载同一业务时，把集群 ID 作为参数传入实例的 `HpcClusterId`，栈内不再重复创建集群资源，避免产生多余的空集群。存量集群可用 [DescribeHpcClusters](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describehpcclusters) 按地域查询（`RegionId` 必填）。

## 输出与易错边界

- 可用 `Fn::GetAtt` 输出：`HpcClusterId`（集群 ID）、`Name`（集群名称）。下游资源或栈输出需要集群 ID 时取 `HpcClusterId`。
- 集群创建成功不等于有可用计算资源；实例可售性仍按[可用性查询](knowledge://clouds/aliyun/products/ecs/availability.md)核实。
- API 元数据或文档检索临时失败，不代表 CreateHpcCluster 或该资源不受支持；结论以官方资源定义与 API 文档复核为准，暂不可核实时如实报告未知。
