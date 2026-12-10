# 管理 EDAS 应用与部署分组

[返回 EDAS 主入口](knowledge://clouds/aliyun/products/edas/edas.md)

`ALIYUN::EDAS::Application` 用于在 ECS 集群中创建 EDAS 应用（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-application)）。应用需要纳入当前栈生命周期，或后续 `ALIYUN::EDAS::DeployGroup` 要引用同栈应用时采用；应用已存在且只需新增分组时，由调用方传入已有 `AppId`，不必重建应用。

`ALIYUN::EDAS::DeployGroup` 用于在 `AppId` 指定的 EDAS 应用下创建部署分组（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-deploygroup#concept-2454932)）。该能力适用于 ECS 集群应用（[部署环境说明](https://help.aliyun.com/zh/edas/getting-started/select-an-environment-to-deploy-applications)）；目标为 Kubernetes 应用时，先核对对应资源或产品能力，不要直接套用本页规则。

## 何时采用

- 新建应用：需要创建应用，或同栈部署分组要引用新应用的 `AppId` 时，使用 `ALIYUN::EDAS::Application`。
- 复用应用：应用已存在且只需要新增分组时，使用 `ALIYUN::EDAS::DeployGroup` 并传入既有 `AppId`。
- 集群选择：集群尚不存在时先创建 `ALIYUN::EDAS::Cluster` 并选择 `ClusterType=2`；集群已存在时直接传入 `ClusterId`。
- 部署包：需要随应用资源提交部署信息时填写 `Deployment`；只注册应用而未收到部署要求时，不要主动添加。

## 创建应用的条件

以下条件依据[官方 `ALIYUN::EDAS::Application` 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-application)：

- `ApplicationName` 必填，string。长度 1～36 个字符，必须以字母开头，可包含英文字母、数字、短横线（`-`）和下划线（`_`）。
- `ClusterId` 为 string，官方属性表标记为必填，指向目标 ECS 集群。官方描述同时提到未指定时使用默认 ECS 集群；编写模板时显式传入目标 `ClusterId`，不要依赖默认集群消除歧义。
- `LogicalRegionId` 用于应用命名空间，填写时须与 `ClusterId` 所在命名空间一致；未填写时按官方文档使用默认命名空间。
- 创建 HSF 应用必须指定 `BuildPackId`，该属性为 integer。
- `ComponentIds` 为 string，常见适用示例包括使用 Apache Tomcat 运行 WAR 包的 Dubbo 应用，或使用标准 Java 运行 JAR 包的 Spring Boot / Spring Cloud 应用；完整组件 ID 与适用条件以官方完整定义为准。
- `EcuInfo` 为可选 string，用于传入已导入 EDAS 的 ECS 实例 ECU ID，多个值用英文逗号分隔。
- `ResourceGroupId` 为可选资源组 ID，需要按资源组管理应用时填写。
- `Deployment` 为可选配置对象；一旦填写，嵌套的 `PackageVersion` 与 `WarUrl` 必填。`PackageVersion` 最长 64 个字符，常用时间戳等可区分版本的值；`WarUrl` 是 WAR 或 JAR 部署包 URL。批次、灰度、分组等可选字段查官方 `Deployment` 属性。
- 可用 `Fn::GetAtt` 输出 `AppId` 与 `Port`；`Port` 官方默认值为 `8080`。

## 创建部署分组的条件

以下条件依据[官方 `ALIYUN::EDAS::DeployGroup` 定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-edas-deploygroup#concept-2454932)：

- 必填属性为 `AppId` 与 `GroupName`，均为 string。
- `AppId` 必须指向目标 EDAS 应用。同栈创建时可引用 `ALIYUN::EDAS::Application` 的 `AppId`；复用存量应用时由参数传入。
- `GroupName` 长度 1～64 个字符，空字符串或超长值会被拒绝。
- 可用 `Fn::GetAtt` 输出 `Id`、`AppId`、`GroupName`。`Id` 是部署分组标识，不是应用 ID，也不要自造 `DeployGroupId` 之类的输出名。

## 组合与复用

- 同栈链路：`Cluster` 输出 `ClusterId` 传给 `Application`；`Application` 输出 `AppId` 传给 `DeployGroup`。
- 复用链路：已有集群直接传 `ClusterId`，已有应用直接传 `AppId`；只有需要新建资源时才创建对应资源。
- 若部署配置需要引用分组，先确认官方支持的创建顺序或复用既有分组 ID；不要让新分组和依赖该应用 `AppId` 的部署配置形成互相依赖。
- 模板校验只能核对结构与引用，不能证明集群、应用或分组在云端存在，也不能证明应用部署成功。

## 易错边界

- `ClusterId`、`AppId`、`Id` 分别标识集群、应用和部署分组，不能混用。
- `Deployment` 的必填字段位于嵌套对象内，正确位置是 `Properties.Deployment`，不要提升到应用 `Properties` 顶层。
- 创建 HSF 应用时漏写 `BuildPackId`，或 Tomcat / 标准 Java 场景漏写 `ComponentIds`，会导致配置不符合目标运行环境要求。
- `BuildPackId` 是 integer，`ComponentIds` 是 string；参数类型不要混用。
- 已有应用场景下重复创建 `ALIYUN::EDAS::Application`，而不是复用 `AppId`，会造成不必要的新资源。
- 不要使用官方输出列表之外的自造属性名。
