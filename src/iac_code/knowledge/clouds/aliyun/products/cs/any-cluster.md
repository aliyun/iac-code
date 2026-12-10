# 创建用户指定的通用 ACK 集群

返回[容器服务 Kubernetes 版（ACK / CS）主参考](knowledge://clouds/aliyun/products/cs/cs.md)。本页说明 `ALIYUN::CS::AnyCluster` 的使用边界；完整属性、内部字段与部署模式按[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842)核对。

## 何时采用

- 仅当用户明确要求使用 `ALIYUN::CS::AnyCluster` 创建集群时选用；未明确指定通用类型时，托管版与 Serverless 形态分别优先使用 `ALIYUN::CS::ManagedKubernetesCluster` 与 `ALIYUN::CS::ASKCluster`。
- 需要让调用方按目标集群形态自行提供完整配置、模板不展开专用类型字段时，也适合本类型。

## 配置与依赖判断

- `ClusterConfig`（Map）是本类型必填属性，承载完整集群配置。VPC、交换机、容器网段等部署字段位于该对象内部，不在资源 `Properties` 顶层。
- 内部键名、类型、枚举与各集群形态的条件必填项未在本页穷举；需要具体字段时查本类型官方文档或 `ROS/GetResourceType` 元数据，不得从 `ManagedKubernetesCluster`、`ASKCluster` 的顶层属性或 CreateCluster API/SDK 参数推断。
- 用户要求整体经参数引用 `ClusterConfig` 时，`Properties` 只写该属性的引用，不替调用方展开内部字段或补默认值。配置中如含密码、kubeconfig 等敏感内容，经参数传入并按用户要求设置 `NoEcho` 等元数据，不硬编码。
- 目标集群是既有集群时经参数传入 ID，不为既有集群声明创建资源；新建集群由本资源输出 `ClusterId`，授权、kubeconfig 数据源等同栈对象按主参考的依赖规则引用。

## 返回值与边界

- `Fn::GetAtt` 官方返回列表包含 `APIServerSLBId`、`ClusterId`、`DefaultUserKubeConfig`、`IngressSLBId`、`Nodes`、`PrivateUserKubConfig`、`ScalingConfigurationId`、`ScalingGroupId`、`ScalingRuleId`、`TaskId`、`WorkerRamRoleName`。集群标识用 `ClusterId`，`TaskId` 是创建任务标识；`PrivateUserKubConfig` 为官方拼写。
- kubeconfig 类返回值敏感，仅在用户明确要求时输出；通常改用 `DATASOURCE::CS::ClusterUserKubeconfig` 控制内网/公网来源与有效期。
- 模板生成与离线校验只证明结构、引用与属性名正确；`ClusterConfig` 内部字段有效性、网络归属、账号权限、库存、部署结果与运行时健康需结合真实环境确认。

## 官方来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-anycluster#concept-2493842
- `ROS/GetResourceType`：https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype
