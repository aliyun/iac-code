# 创建 SAE 命名空间

每个地域自带默认命名空间。需要分环境管理应用时，可按[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)与[通过命名空间隔离开发/测试/生产环境](https://help.aliyun.com/zh/sae/configure-namespaces-to-isolate-development-environment-test-environment-and-production-environment)新建自定义命名空间。先[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)，再按[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)安排启停。已有命名空间可[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)或按[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)核实接管条件。

每个地域自带默认命名空间；只有当默认命名空间不能满足业务隔离需求（如按开发、测试、生产分环境管理应用、一键启停）时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)、[通过命名空间隔离开发/测试/生产环境](https://help.aliyun.com/zh/sae/configure-namespaces-to-isolate-development-environment-test-environment-and-production-environment)）。若要先在默认命名空间、同一 VPC 多命名空间、不同 VPC 或不同地域之间做选择，见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。若目标命名空间已存在、只需读取信息，改用数据源，见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)；接管已有命名空间见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。多环境规划中「先定隔离、再治闲置成本」的顺序与启停能力的核实边界见[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。

## 依赖与前提

- 命名空间归属某个地域；ROS 中地域由资源栈决定。使用完整 `RegionId:LogicalId` 格式时，地域前缀应与目标地域一致，可用 `Fn::Sub` 结合伪参数 `ALIYUN::Region` 拼接（官方示例写法）；`GetResourceType` 属性摘要还列出短格式 `LogicalId`，短格式不带地域前缀，归属仍由栈所在地域决定。
- 控制台创建命名空间的前提是已有专有网络 VPC；一个命名空间与 VPC 的关联规则、切换前提与按隔离需求选择组合见[按隔离需求选择 SAE 命名空间隔离层级](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-levels.md)。
- **ROS 与控制台的差异**：`ALIYUN::SAE::Namespace` 的资源定义只有 `NamespaceId`、`NamespaceName`、`NamespaceDescription` 三个顶层字符串属性，没有 VPC 绑定属性；VPC 关联需在控制台或对应 API 处理，或先经 `GetResourceType` 核实资源定义是否已扩展，不要在模板里臆造 `VpcId` 等字段。绑定结果可通过数据源输出 `VpcId`、`VSwitchId` 等读取。

## 关键属性与更新行为

依据 [ALIYUN::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)，属性均为 `Resources.<逻辑ID>.Properties` 下的顶层字符串，无嵌套配置对象；不要按 API/SDK 参数推断 ROS 层级。

- `NamespaceId`（string，必填，**不允许更新**）：命名空间 ID。官方文档取值形如 `RegionId:LogicalId`（常见示例 `cn-hangzhou:test`），官方约束写明 `LogicalId` 可包含小写英文字母或数字，未明示其他字符与长度上限；`GetResourceType` 属性摘要还列出 `logicalId` 短格式。这些是常见示例与已列约束而非完整取值规则，完整定义以官方文档为准；命名空间创建后 ID 不支持修改（控制台文档同样明确），标识必须在设计期确定，后续变更只能走新建/替换路径并按 ROS 更新行为核实影响；接管配置后的导入或替换决策与既有资源保护见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。
- `NamespaceName`（string，必填，允许更新）：命名空间名称，创建后可编辑，官方未列额外约束。
- `NamespaceDescription`（string，可选，允许更新）：描述，仅在需要时填写。

可用输出属性（`Fn::GetAtt`）仅 `NamespaceId`。返回的 `NamespaceId` 是否带地域前缀，现有摘录未明确，链路对格式敏感时先经官方文档或 `GetResourceType` 核实；`Ref` 返回值未覆盖，使用前同样查询官方定义，优先用 `Fn::GetAtt`。

最短局部片段（资源节选，非完整模板；标识也可由 `Ref` 参数传入）：

```json
{
  "Type": "ALIYUN::SAE::Namespace",
  "Properties": {
    "NamespaceId": {"Fn::Sub": "${ALIYUN::Region}:demo"},
    "NamespaceName": "测试环境"
  }
}
```

## 易错边界

- 把官方未列的字符当作已允许，或自造完整校验白名单：官方约束只写明 `LogicalId` 可包含小写英文字母或数字，稳妥取值用该字符集；确需其他字符先查官方完整定义。

- 把数据源短版 ID 的“不超过 20 字符、仅小写字母数字”约束加到完整 ID 输入，或按自定参数名改属性拼写：约束归属、参数声明字段与输出引用边界见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
