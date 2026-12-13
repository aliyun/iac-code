# 部署 Helm 应用

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ApplicationDeployment` 的适用条件、必填输入、不可更新约束与输出引用；字段事实依据[官方 ApplicationDeployment 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)与 [ROS GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)。

## 何时采用

- 已有目标集群（同栈新建集群资源引用，或经 String 参数传入既有集群 ID），需要按 Chart 请求地址把 Helm 应用部署到指定命名空间与指定应用名时，声明 `ALIYUN::CS::ApplicationDeployment`。该类型执行应用部署，不创建集群或节点池；集群创建选型见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。
- 与 `ALIYUN::CS::ClusterApplication` 分工不同：后者把 Kubernetes YAML 清单字符串（`YamlContent`）应用到集群，本类型按 `ChartUrl` 部署 Helm Chart，`Type` 仅取 `helm`，不接收裸 YAML 清单；按内容形态选类型，两者输入形态与可更新性都不同，不能互相替代，见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。
- 与 `ALIYUN::CS::ClusterAddons` 分工不同：后者为集群安装组件（addon），本类型部署业务 Helm 应用，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。
- 与 `ALIYUN::CS::ClusterHelmApplication` 分工不同：后者同样按 `ChartUrl` 部署 Helm 应用，但必填项、可更新性与输出不同（本类型全部属性不可更新、输出仅 `TaskId`），并提供 `IgnoreExisting` 同名冲突策略与 `WaitUntil` 就绪等待，`ChartUrl`/`ChartValues` 可栈内更新；需要这些能力或排查同名冲突、授权与校验问题时见[排查 Helm 应用部署故障](knowledge://clouds/aliyun/products/cs/helm-application-troubleshooting.md)。
- 与 `ALIYUN::ACK::Template` 分工不同：后者只把 YAML 保存为编排模板资产，保存不代表已部署，见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)。
- 已知集群 ID 直接经参数引用，不重复创建集群；按名称、类型等条件定位集群用列表查询，需要读取集群详情输出时用单集群详情查询，见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。

## 必填输入与建栈前定案

- 必填属性共五个，官方属性表均为 String：`ClusterId`（目标集群 ID）、`ChartUrl`（Chart 请求地址，官方摘要要求为有效 URL，由调用方提供）、`Namespace`（应用命名空间，目标命名空间须可用）、`Name`（应用名称）、`Type`（应用部署类型，官方取值仅 `helm`）。官方摘要标注 `Name` 与 `Namespace` 长度为 3~64 个字符；完整约束以官方资源定义为准。
- `Values` 可选，类型为 Map，承载应用的自定义值；官方摘要说明该 Map 会被转换为 YAML 文本传给 Helm 部署。不要把 `Values` 写成 YAML/JSON 字符串，这与 `ClusterApplication.YamlContent` 的字符串形态相反。敏感自定义值经参数传入（可用 `NoEcho` 遮蔽），不硬编码进模板明文。
- 官方属性表所列全部属性（`ClusterId`、`ChartUrl`、`Namespace`、`Name`、`Type` 与可选的 `Values`）均不允许更新：目标集群、Chart 地址、命名空间、应用名、类型与自定义值都须在建栈前定案。更换 Chart 版本或调整自定义值不能靠栈内原地更新完成；确需变更时另行规划资源重建，并先评估对既有已部署应用的影响。频繁迭代 Chart 版本或 `Values` 的场景要在选型时先规划变更方式。
- 同栈新建集群时，`ClusterId` 用 `Ref` 集群资源或 `Fn::GetAtt` 取其 `ClusterId`，引用形成隐式依赖，部署发生在集群创建之后；既有集群 ID 经参数传入时集群在模板外，不重复创建集群，也不能对模板外集群写 `DependsOn`。
- 目标命名空间须在建栈前确认可用；官方摘录未说明命名空间不存在时的行为，不据此推断会自动创建命名空间。

## 输出引用与易错边界

- 官方 `Fn::GetAtt` 返回属性仅 `TaskId`（应用部署的任务 ID），用 `{"Fn::GetAtt": ["<资源逻辑ID>", "TaskId"]}` 写入 `Outputs` 或供后续引用以跟踪本次部署任务；不要对官方未列出的属性使用 `Fn::GetAtt`，也不要按 `ClusterApplication` 的 `ClusterId`/`WaitUntilData` 返回列表推断本类型输出。
- 按环境或模式只在部分场景部署时，为本资源与引用 `TaskId` 的输出声明同一 ROS `Condition`：条件不成立时不部署、不输出，避免输出引用未创建的资源；条件成立时五个必填属性要求不变。条件定义与语法见[ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- `Type` 官方当前仅支持 `helm`，不要臆造其他部署类型取值；未来取值变化以官方属性定义为准。
- `TaskId` 只标识部署任务，不代表 Helm 应用已安装或就绪；模板静态校验通过也不代表 Chart 可拉取、命名空间与权限满足要求或部署成功。Chart 地址可达性、镜像可拉取、RBAC、配额与应用就绪状态需在资源栈执行后结合真实环境确认。
- 常见错误：漏写五个必填属性之一；把 `Values` 写成字符串；期望通过栈更新更换 Chart 地址或自定义值。
- 属性完整定义与可运行示例见[官方 ApplicationDeployment 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-applicationdeployment)；字段缺口与资料冲突的处理见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。
