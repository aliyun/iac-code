# ROS 导入 SAE 命名空间操作细节

本页属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，是[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的执行细节。只在入口分流已命中“接管配置且无需更换标识”、并准备执行导入时读取。

## 前置核实

依据[资源导入概览](https://help.aliyun.com/zh/ros/user-guide/overview-6)、[使用现有资源创建资源栈](https://help.aliyun.com/zh/ros/user-guide/create-a-stack-by-importing-an-existing-resource)与[将现有资源导入资源栈](https://help.aliyun.com/zh/ros/user-guide/import-an-existing-resource-to-a-stack)：

- 先核实 `ALIYUN::SAE::Namespace` 支持偏差检测和资源导入，并确认未把同一资源导入多个资源栈；未确认前不承诺纳管。
- 按[获取待导入资源的标识符属性](https://help.aliyun.com/zh/ros/user-guide/obtain-a-resource-identifier-property-for-resource-import)，先调用 `GetResourceTypeTemplate` 取得类型模板，再用 `GetTemplateSummary` 查看 `ResourceIdentifierSummaries[].ResourceIdentifiers`。`NamespaceId` 是命名空间唯一标识，预期作为识别值，但确切标识符属性以上述核实结果为准。
- 待导入模板必须包含 `ALIYUN::SAE::Namespace` 的必填属性 `NamespaceId`、`NamespaceName`，并为该资源设置 `DeletionPolicy: Retain`。

## 操作路径

- 为已有资源栈补充导入：资源栈列表 > 目标栈操作列 > 导入资源。
- 用现有资源创建新资源栈：资源栈列表 > 资源导入。
- 两条路径都在“识别资源”页输入待导入资源的标识符值，创建更改集并执行后完成导入。

API 路径为 `CreateChangeSet` 且 `ChangeSetType` 为 `IMPORT`，在 `ResourcesToImport` 中给出 `LogicalResourceId`、`ResourceType` 与 `ResourceIdentifier`；`ResourceIdentifier` 是「标识符属性名→值」的 JSON 字符串，仅在指定 `ResourcesToImport` 时三者必填（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)）。用现有资源创建新栈也可基于 `TemplateScratchId`（资源纳管场景，仅导入类型变更集、仅创建新栈时有效）。

## 模板位置与导入后验证

`DeletionPolicy` 是资源块顶层属性，与 `Type`、`Properties` 平级，不能写进 `Properties`。最短局部片段（仅展示位置，非完整模板）：

```json
"ExistingNamespace": {
  "Type": "ALIYUN::SAE::Namespace",
  "DeletionPolicy": "Retain",
  "Properties": {
    "NamespaceId": "cn-hangzhou:demo",
    "NamespaceName": "生产环境"
  }
}
```

导入后执行偏差检测，确认模板配置与实际配置一致；发现偏差先核对模板属性与实际命名空间，不用查询数据源替代导入。
