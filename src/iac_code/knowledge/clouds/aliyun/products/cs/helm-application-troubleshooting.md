# 排查 Helm 应用部署故障（ClusterHelmApplication）

返回主参考：[容器服务 Kubernetes 版（ACK / CS）](knowledge://clouds/aliyun/products/cs/cs.md)。本页覆盖 `ALIYUN::CS::ClusterHelmApplication` 的用途、依赖、建栈前定案，以及同名冲突、授权副作用、校验范围与删除边界的排查；字段事实依据[官方 ClusterHelmApplication 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterhelmapplication)与 [GetResourceType 属性摘要](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterhelmapplication#concept-8f4eb12)。

## 何时采用

- 需要按 Chart 请求地址（`ChartUrl`）把 Helm 应用部署到既有集群（同栈新建集群资源，或经 String 参数传入既有集群 ID），并由资源栈管理其创建、更新与删除时，声明本类型。它执行部署与配置管理，不是只读查询，也不创建集群或节点池；集群选型见[创建集群](knowledge://clouds/aliyun/products/cs/cluster-creation.md)。
- 必填 `ChartUrl`、`ClusterId`、`Name`，均为 String。`ChartUrl` 须为可访问的 HTTP 或 HTTPS 地址（schema 约束前缀 `^(http|https)://`）；`Name` 是 Helm release 名称。`ClusterId` 引用同栈集群资源形成隐式依赖，部署发生在集群创建之后；既有集群经参数传入，不重复创建集群，也不能对模板外集群写 `DependsOn`。定位与查询集群见[查询集群、获取凭证与授权](knowledge://clouds/aliyun/products/cs/cluster-access-and-query.md)。
- 与 `ALIYUN::CS::ApplicationDeployment`（同样按 `ChartUrl` 部署 Helm 应用）的分工只按官方属性表可核对的差异判断：本类型必填三项，`Namespace` 可选，`ChartUrl`/`ChartValues` 可更新，提供 `IgnoreExisting` 同名冲突策略、`Credential` 仓库凭证与 `WaitUntil` 就绪等待，输出 `ClusterId`/`WaitUntilData`；后者 `Namespace`、`Name`、`Type`（仅 `helm`）也必填，全部属性不可更新，输出仅 `TaskId`。需要冲突策略、就绪等待或栈内迭代 Chart 地址与自定义值时用本类型，其余差异不臆造，见[部署 Helm 应用](knowledge://clouds/aliyun/products/cs/helm-application-deployment.md)。
- 部署裸 YAML 清单用 `ALIYUN::CS::ClusterApplication`（见[部署容器应用](knowledge://clouds/aliyun/products/cs/cluster-application.md)），安装集群组件用 `ALIYUN::CS::ClusterAddons`（见[安装集群组件](knowledge://clouds/aliyun/products/cs/cluster-addons.md)），只保存编排模板资产用 `ALIYUN::ACK::Template`（见[管理 Kubernetes 编排模板](knowledge://clouds/aliyun/products/cs/kubernetes-template.md)）；只读取集群内已有对象用 `DATASOURCE::CS::ClusterApplicationResources`，查询不能代替部署。

## 建栈前定案：可更新与不可更新

- 官方属性表中 `ClusterId`、`Name`、`Namespace`、`Credential`、`ValidationMode`、`IgnoreExisting` 不允许更新；`ChartUrl`、`ChartValues`、`RolePolicy`、`WaitUntil`、`NamespaceDeletion` 允许更新。
- 变更不可更新属性不能靠栈内原地更新完成，须规划资源重建（替换更新或重新创建），并先按下文删除边界评估对已部署应用的影响。目标集群、应用名、命名空间、冲突策略与校验模式都要在建栈前定案；迭代 Chart 地址与自定义值可走栈更新。
- `ChartValues` 是 Map，经 Json 参数传入对象，不要写成 YAML/JSON 字符串；敏感自定义值经参数传入（可用 `NoEcho` 遮蔽），不硬编码进模板明文。
- `Credential`（Map，不可更新，子属性 `UserName`、`Password` 必填）仅当 `ChartUrl` 为 ACR 仓库地址时生效；仓库凭据经参数传入，公网 HTTP(S) Chart 地址不需要该属性。Chart 拉取失败先核对地址可达性与协议，ACR 仓库地址再核对 `Credential` 是否正确提供。

## 同名冲突：默认报错与三种忽略模式

- 现象：目标集群内已存在与 `Name` 同名的 Helm 应用，创建阶段报错。默认 `IgnoreExisting=Disabled` 时同名即报错，这是默认冲突保护而非模板语法错误；先排查同名 release，不要误判为 Chart 拉取失败。
- 三种取值语义（书写以 `GetResourceType` 的 `AllowedValues` 为准）：
  - `Disabled`（默认）：存在同名 Helm 应用时创建报错，适合要求全新创建、冲突即失败的场景。
  - `SkipInstallIfExisting`：存在同名应用时仅跳过创建过程，更新与删除阶段不因此被忽略——既有同名应用仍由本资源继续操作，删栈可能回收它；只想避免创建报错又要保留既有应用时选下一种模式。
  - `SkipAllOperationsIfExisting`：跳过创建；且该应用若非本资源创建，更新与删除阶段也一并忽略——既有应用不会被本栈接管，删栈也不会回收它，不能把它当作整体回滚或生命周期接管。
- 拼写差异：官方中文正文写作 `SkipInstallifExisting`、`SkipAlloperationsIfExisting`，而 `GetResourceType` 的 `AllowedValues` 为 `SkipInstallIfExisting`、`SkipAllOperationsIfExisting`。模板按 `AllowedValues` 书写；遇取值校验错误先核对大小写并用 `GetResourceType` 复核，不要原样反复重试。
- 该属性不可更新：冲突策略须在建栈前定案，建栈报错后再调整须走资源重建。排查顺序：确认目标集群与命名空间内是否确有同名 release → 确认应用归属（本栈创建还是既有）→ 按归属选忽略模式 → 评估删除边界后再定重建方案。期望删栈回收应用时，不要用 `SkipAllOperationsIfExisting` 接管他人创建的应用。
- `IgnoreExisting` 是可选属性：沿用默认 `Disabled` 的同名报错保护时不必显式写入，只有需要跳过创建、或需要忽略既有应用的更新与删除时才声明它。
- 下面的最小局部片段只示意冲突策略的写法，不代表每次部署都要携带该属性；`ChartUrl`、`ClusterId`、`Name` 三个必填属性才是部署基线，其余可选属性按实际部署需要取舍（参数由调用方提供，完整模板与可运行示例见官方文档）：

```json
"Properties": {
  "ClusterId": {"Ref": "ClusterIdParam"},
  "ChartUrl": {"Ref": "ChartUrlParam"},
  "Name": {"Ref": "NameParam"},
  "IgnoreExisting": "SkipAllOperationsIfExisting"
}
```

## 授权副作用与校验范围

- `RolePolicy`（允许更新）：默认 `EnsureAdminRoleAndBinding` 会自动创建名为 `ros:application-admin:${user-id}`、具管理员权限的角色并绑定到当前用户——这是默认即发生的授权副作用，建栈前先评估。选 `None` 不执行任何操作，部署前须自查部署身份的角色关联策略是否满足要求，否则权限不足会拖到部署阶段才暴露。官方属性表要求无论取值如何，部署前都检查当前用户角色关联的策略。
- `ValidationMode`（不可更新）：`Basic` 仅做基本验证（如集群是否存在）；`Strict` 在基本验证之外还校验 `WaitUntil` 的合法性。配置了 `WaitUntil` 且希望其配置错误在校验期暴露时，建栈前选 `Strict`；`Basic` 下 `WaitUntil` 的配置错误不会在校验期被发现，只会在执行阶段显现。`ClusterId` 指向不存在的集群时基本验证即会失败。`ValidationMode` 不可更新而 `WaitUntil` 可更新：建栈后再追加等待条件无法改用 `Strict`，要在建栈前一并定案。
- `WaitUntil`（List，允许更新，官方 schema 标注长度 1~5）：创建或更新开始后等待直到所有条件满足。条件项 `Kind`（Kubernetes 资源类型）、`Name`（资源名称）、`Operator`（比较操作符）必填且允许更新；`Stage` 可选、不可更新，取 `Create/Update`（默认，创建与更新阶段等待）或 `Delete`（删除阶段等待）；`JsonPath`、`Value`、`Namespace` 可选且允许更新；`ValueType` 默认 `String`，`Timeout` 单位秒（默认值以官方完整定义或 `GetResourceType` 复核），`FirstMatch` 为 Boolean、开启后只输出首个匹配值。子属性完整定义与取值见官方 WaitUntil 属性表，不据部分示例推断完整枚举。
- 校验通过只证明静态结构与引用关系符合资料，不代表 Chart 可拉取、镜像可拉取、RBAC、配额与就绪状态满足要求；就绪状态用 `WaitUntil` 表达，部署结果须在栈执行后结合真实环境确认。

## 命名空间与删除边界

- `Namespace` 可选、不可更新，默认 `default`；官方说明命名空间不存在时 ROS 会自动创建；删栈时该命名空间是否随之删除由 `NamespaceDeletion` 决定，完整条件以官方属性定义为准，不据部分摘录推断。
- `NamespaceDeletion`（Boolean，允许更新）控制删除时是否删除 `Namespace` 指定的命名空间。命名空间属于 `default`、`kube-node-lease`、`kube-public`、`kube-system`、`arms-prom` 时，无论取值如何都不会被删除——这是设计约束而非故障，不要依赖它清理系统命名空间。
- 属性名以属性表与 schema 的 `Namespace`/`NamespaceDeletion` 为准；官方描述文字中出现的 `DefaultNamespace`、`DefaultNamespaceDeletion` 是不一致写法（这两个名字属 `ALIYUN::CS::ClusterApplication`），不要套用到本类型，存疑时用 `GetResourceType` 复核。
- 删栈前评估两件事：应用是否会被回收（`SkipAllOperationsIfExisting` 对非本资源创建的应用忽略删除）、命名空间是否会被删除（`NamespaceDeletion` 与系统命名空间保护）。

## 输出引用与常见错误

- 官方 `Fn::GetAtt` 返回属性仅 `ClusterId` 与 `WaitUntilData`（`WaitUntil` 中每个 JsonPath 的值列表）。把部署目标集群 ID 传给输出或下游时用 `Fn::GetAtt` 取 `ClusterId`，不要用 `Ref` 引用资源自身代替返回属性；不要对官方未列出的属性使用 `Fn::GetAtt`，也不要按 `ApplicationDeployment` 的 `TaskId` 或数据源返回属性推断——部署资源与只读数据源、不同部署类型的返回属性各不相同，出现类型或输出错误时逐类核对其各自支持的返回属性。
- `ChartUrl` 有 HTTP/HTTPS 前缀约束，绑定值不是 Chart 地址时会触发约束校验失败；`ChartUrl`、`ClusterId`、`Name` 缺值或绑定错误都属于输入问题，逐项核对实际绑定、参数类型（String）与下游引用，确认没有误用另一资源的输入，不要当作云端故障反复重试。输入也不要搬用 `ClusterApplication` 的 `YamlContent` 或 `ApplicationDeployment` 的 `Values`/`Type`；Map 与 List 属性按对象、列表形态传入。参数必填性与字段取舍的通用规则见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。
- 只在部分场景部署时，为本资源与引用其属性的输出声明同一 ROS `Condition`，避免输出引用未创建的资源；条件成立时三个必填属性要求不变。语法见 [ROS Conditions](https://help.aliyun.com/zh/ros/user-guide/conditions)。
- 常见错误：漏写三个必填属性之一；默认 `Disabled` 的同名报错误判为 Chart 问题；`IgnoreExisting` 取值大小写与 `AllowedValues` 不符；把 `ChartValues` 写成字符串；期望栈更新原地修改 `Name`、`Namespace`、`IgnoreExisting` 或 `ValidationMode`；忽视默认 `RolePolicy` 会创建并绑定管理员角色；配了 `WaitUntil` 却用 `Basic` 校验而未能提前暴露配置错误；期望删栈回收既有同名应用或删除系统命名空间；按描述文字误写 `DefaultNamespace`。
- 官方文档页属性表可能缺少个别属性行（如 `IgnoreExisting`、`NamespaceDeletion`），不能据缺行断言属性不存在，以 `GetResourceType` 与官方完整定义为准。字段缺口、部分取值与临时网络失败的处理顺序见[字段核对与资料查询](knowledge://clouds/aliyun/products/cs/schema-lookup.md)。
