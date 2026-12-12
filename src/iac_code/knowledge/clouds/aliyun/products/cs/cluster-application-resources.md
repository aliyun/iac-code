# 查询集群内 Kubernetes 资源

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `DATASOURCE::CS::ClusterApplicationResources` 的适用条件、依赖、筛选与输出引用：列出集群内指定 Kind 的 Kubernetes 资源信息，供下游资源或栈输出引用；只读查询，不创建或修改集群内对象。字段事实依据[官方数据源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusterapplicationresources)与 [GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)。

## 何时采用与选型边界

- 场景：已有目标集群（同栈集群资源引用，或经 String 参数传入既有集群 ID），下游资源或栈输出需要读取集群内指定类型对象（如 Service、ConfigMap、Namespace）的信息。
- 与既有查询分工（见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)）：按条件定位集群用 `DATASOURCE::CS::KubernetesClusters`；读集群自身运行详情（`MasterUrl`、`State`、版本、网络等）用 `DATASOURCE::CS::KubernetesCluster`；节点池用 `DATASOURCE::CS::ClusterNodePools`；访问凭证用 `DATASOURCE::CS::ClusterUserKubeconfig`。集群详情查询不返回集群内 Kubernetes 对象，读集群内资源用本数据源，不用上述类型替代。
- 部署与查询分开：部署 YAML 清单用 `ALIYUN::CS::ClusterApplication`（见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)），按 Chart 部署 Helm 应用用 `ALIYUN::CS::ApplicationDeployment`（见[部署 Helm 应用](knowledge://clouds/aliyun/products/cs/helm-application-deployment.md)），只保存编排模板资产用 `ALIYUN::ACK::Template`（见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)）；本数据源只读取集群内已有对象。部署/安装资源 `WaitUntil` 就绪等待中的 `Kind`、`JsonPath`、`FirstMatch` 子属性是部署条件的一部分，不能替代本数据源把查询结果供下游或输出引用，见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)。

## 依赖与建栈前定案

- `ClusterId`（String，必填）不允许更新：目标集群须在建栈前定案。更换集群不能靠栈更新原地修改该属性，须重建该数据源资源，并评估依赖它的输出与下游资源。
- 依赖闭合：`ClusterId` 直接 `Ref` 同栈集群资源或 `Fn::GetAtt` 取其 `ClusterId` 时形成隐式依赖，查询发生在集群创建之后；未直接引用时用 `DependsOn` 指向本模板集群资源。模板外集群不能作为 `DependsOn` 目标，既有集群 ID 来自参数时不写 `DependsOn`。
- 查询同栈刚部署的对象时，仅依赖集群不够：`ClusterId` 只把查询排在集群创建后，不保证应用已下发。未直接引用部署资源返回值时，用 `DependsOn` 指向 `ALIYUN::CS::ClusterApplication` 或 `ALIYUN::CS::ApplicationDeployment` 资源；官方 Compute Nest 示例通过依赖链保证查询在部署完成后发生：查询 `DependsOn` 部署后的等待资源，该资源再依赖部署资源（见文末来源）。
- 目标对象须在查询时已存在，数据源不会创建缺失的 Namespace、Service 或 ConfigMap；查询成功也不代表应用就绪，就绪等待用部署资源的 `WaitUntil` 表达，见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)。

## 查询范围与筛选决策

- `Kind`（String，必填、无默认值）允许更新，取值限官方枚举，常见如 `ConfigMap`、`Service`、`Pod`、`Namespace`、`Secret`、`Node`、`Event`；完整取值以官方文档为准，不填未列出的类型。经参数传入 `Kind` 时同样须落在官方枚举内，调用方收窄取值不改变数据源自身的约束。
- `Name`、`Namespace`、`ApiVersion` 可选、允许更新，用于缩小范围：`Name` 定位单个对象；`Namespace` 限定命名空间（GetResourceType 摘要标注默认 `default`，中文属性表未标注默认值；查询非 `default` 命名空间的对象时显式传入 `Namespace`，不依赖默认值）；`ApiVersion` 在同 Kind 多版本时指定 API 版本。命名空间过滤对集群级对象（如 `Namespace`、`Node`）的影响官方摘录未展开，以官方定义为准，不推断。
- 关键输出差异：官方标注 `items` 仅在未指定 `Name` 时返回；指定 `Name` 时按名称过滤，`Response` 不含 `items`；未指定 `Name` 时返回集合，`Response` 含 `items`。需要列表时不要误加 `Name`，指定 `Name` 后不要再按 `items` 列表取值。
- `JsonPath` 可选、允许更新，用 JsonPath 表达式筛选输出；官方示例使用 `$.status.loadBalancer.ingress[0].ip` 这类 `$.` 路径。需要单个字段时优先在查询侧用 `JsonPath` 筛选，再按官方返回结构引用。指定 `JsonPath` 后 `Response` 返回筛选结果，输出侧不要再套未筛选的 `metadata`/`items` 结构；表达式本身仍按查询到的资源结构（未指定 `Name` 时含 `items`）编写。筛选后的返回形态官方未展开，以实际返回为准。
- `FirstMatch` 可选、允许更新，默认 `false`：`true` 仅返回 JsonPath 过滤结果中的第一个匹配，`false` 返回全部匹配。它作用于 JsonPath 过滤结果，不是资源数量过滤器；需要单值输出时组合 `JsonPath` 与 `FirstMatch: true`，需要完整列表时保持默认。

## 输出引用与最小片段

- 官方 `Fn::GetAtt` 返回属性仅 `Response`（Map）：含 `metadata`（如 `resourceVersion`）、`apiVersion`（如 `v1`）、`kind`（资源类型，返回集合时通常形如 `ServiceList`；取值以官方枚举为准，不要按 `<Kind>List` 惯例自行拼接，官方枚举中 `Namespace` 查询即对应 `Namespace`），未指定 `Name` 时还含 `items`（资源详情列表，元素结构随 Kind 变化）。不要臆造 `ClusterId`、`Kind`、`Items`、`Config` 等返回属性；完整结构以官方文档与实际返回为准。
- 最小查询声明只需 `ClusterId` 与 `Kind` 两个必填属性，输出直接 `Fn::GetAtt` 取 `Response`；`Name`、`Namespace`、`ApiVersion`、`JsonPath`、`FirstMatch` 都是可选收窄或筛选手段，不需要时不写。
- 最小局部片段（按命名空间查询指定 Service 并提取其 LoadBalancer IP；参数由调用方提供，改自官方 Compute Nest 示例，完整可运行模板见官方文档）：

```json
"ServiceIpQuery": {
  "Type": "DATASOURCE::CS::ClusterApplicationResources",
  "Properties": {
    "ClusterId": {"Ref": "ClusterIdParam"},
    "Kind": "Service",
    "Name": {"Ref": "ServiceNameParam"},
    "Namespace": {"Ref": "NamespaceParam"},
    "JsonPath": "$.status.loadBalancer.ingress[0].ip",
    "FirstMatch": true
  }
}
```

```json
"ServiceIp": {"Value": {"Fn::GetAtt": ["ServiceIpQuery", "Response"]}}
```

- 片段只表达查询与筛选声明，不预设云端一定返回该字段；实际字段存在性取决于集群内对象状态（如该 Service 是否已分配 LoadBalancer IP）。
- 只按命名空间取某类对象的字段、不需要单个对象时，省略 `Name`，让 `Response` 保留 `items`，再用 JsonPath 从列表提取；下例表达式按官方 `Response` 结构（`items` 为资源详情列表）组合，非官方示例，字段存在性以实际返回为准：

```json
"ConfigMapNames": {
  "Type": "DATASOURCE::CS::ClusterApplicationResources",
  "Properties": {
    "ClusterId": {"Ref": "ClusterIdParam"},
    "Kind": "ConfigMap",
    "Namespace": {"Ref": "NamespaceParam"},
    "JsonPath": "$.items[*].metadata.name"
  }
}
```

输出同样用 `{"Fn::GetAtt": ["ConfigMapNames", "Response"]}`；未写 `FirstMatch` 即默认 `false`，保留全部匹配，改成 `true` 则只取首个匹配。

## 栈更新与刷新

- `RefreshOptions` 可选、允许更新，取 `Never`（默认）或 `Always`：`Never` 在栈更新时不刷新数据源，`Always` 始终刷新。需要跟踪集群内对象变化（如应用更新后读取 Service 状态、ConfigMap 内容）时选 `Always`；只读取建栈时即可确定的静态信息时保持 `Never`。
- 该策略只决定栈更新时是否重新查询，返回值仍是查询时刻的快照；选 `Never` 时不要把栈内旧查询值当作集群实时状态。
- `Kind`、`Name`、`Namespace`、`ApiVersion`、`JsonPath`、`FirstMatch`、`RefreshOptions` 允许更新，调整筛选条件可按栈更新处理；更换集群须重建（见上文）。

## 易错边界

- `Kind` 为 `Secret` 等敏感对象时，返回值可能包含敏感数据；仅在用户明确要求时写入栈输出并控制共享范围，不写入日志或公开材料。
- 按环境或模式条件化查询时，本数据源与引用 `Response` 的输出声明同一 ROS `Condition`；条件不成立时不查询、不输出，条件成立时必填属性仍须完整。
- 常见错误：用单集群详情查询读集群内对象；期望栈更新更换 `ClusterId`；指定 `Name` 后仍期待 `items`；指定 `JsonPath` 后仍按未筛选的 `items` 取值；省略 `Namespace` 却期望查到非 `default` 命名空间的对象；把 `FirstMatch` 当作限制资源数量的过滤器；查询同栈应用却只依赖集群；把默认 `Never` 下的旧查询值当作实时状态。

官方依据：[DATASOURCE::CS::ClusterApplicationResources](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusterapplicationresources)、[GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)、[Compute Nest 文件部署包（JsonPath 与部署后查询依赖链示例）](https://help.aliyun.com/zh/compute-nest/file-deployment-package)。字段缺口与资料冲突处理见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。
