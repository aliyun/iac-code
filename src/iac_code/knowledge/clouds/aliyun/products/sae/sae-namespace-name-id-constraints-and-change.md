# SAE 命名空间名称、描述与标识短段约束分流

`ALIYUN::SAE::Namespace` 的显示名称、描述和标识各有约束。创建见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)，参数见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。

## 三类输入与约束归属

依据 [ALIYUN::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)，三者是独立输入：

- `NamespaceName`：必填、允许更新，是命名空间显示名称；官方约束列为「无」。不得把 `LogicalId` 的小写英文字母或数字约束套到名称，也不得据此自造名称长度或字符校验。
- `NamespaceDescription`：可选、允许更新；官方约束列为「无」，不需要时省略。
- `NamespaceId`：必填、不允许更新，取值形如 `RegionId:LogicalId`（常见示例 `cn-hangzhou:test`）；短段 `LogicalId` 可包含小写英文字母或数字；其他字符与长度是否可用官方未明示。该字符约束只属于标识短段，不得因名称「无约束」而放宽；未明示的短段规则不外推到其他输入，需要时查官方完整定义。

官方资源定义未列「名称必须与标识短段一致」的要求：名称与短段是两个输入，不互推，不臆造一致性校验，也不得用名称改写标识或用标识反推名称。组织另有命名规范时，以调用方对该输入的明确要求为准；未覆盖的字段约束按[SAE 资源字段核对与查询入口](knowledge://clouds/aliyun/products/sae/schema-lookup.md)核实，不在正文推断。

## 变更分流：先比对标识，再处理显示信息

1. **仅改名称或描述**：`NamespaceName`、`NamespaceDescription` 允许更新，修改模板属性后走栈更新；这不是标识变更，不应因此更换 `NamespaceId`、新建或导入。`DeletionPolicy: Retain` 只管删除或移除，不冻结这两项可更新属性。
2. **标识必须变化**：短段或地域前缀变化都会形成新的 `NamespaceId`；该属性不允许更新，模板换 ID 指向新建/替换路径。先核对应用与网络影响，并按[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)保护旧资源。换后盘点仍见旧目标时，先按[SAE 命名空间换标识后盘点仍见旧目标的条件排查](knowledge://clouds/aliyun/products/sae/sae-namespace-old-target-after-id-change.md)分流。
3. **现值或对象不明**：先[查询命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)并核实目标，再决定是否更新。

## 参数校验落点

- 调用方明确限制名称或描述时，把限制落在对应输入；未明确限制时不为「与短段对齐」自加 `AllowedPattern`、`MaxLength` 或一致性校验。
- 小写英文字母或数字约束只属于标识短段；完整 `NamespaceId`、数据源短版 ID、名称与描述的既有边界见[SAE 命名空间参数绑定与输出引用核对](knowledge://clouds/aliyun/products/sae/sae-namespace-binding-and-outputs.md)。
