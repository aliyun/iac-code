# 复用与查询已有备份仓库（DATASOURCE::HBR::Vault）

## 何时采用

仓库已由其他栈、控制台或人工创建，本栈只需读取其容量、状态、冗余类型等元数据，或把仓库 ID 传给其他资源时，用本数据源按 `VaultId` 查询单个仓库。它是只读查询：同样声明在 `Resources` 中，`Properties` 是查询入参，查询结果通过 `Fn::GetAtt` 读取；不创建云端资源，仓库生命周期不由本栈管理，查询前提是目标仓库已存在。需要随栈新建仓库时见[创建备份仓库](knowledge://clouds/aliyun/products/hbr/create-vault.md)。资源定义见[官方 DATASOURCE::HBR::Vault](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)。

## 查询入参与 VaultId 来源

`VaultId`（string，必填）：待查询仓库的 ID。常见两种来源（最短局部片段，占位符示意，非完整模板）：

- 调用方以 String 参数提供仓库 ID：

```json
"Properties": { "VaultId": { "Ref": "<参数逻辑 ID>" } }
```

- 同栈新建的仓库：引用仓库资源的 `VaultId` 输出，形成显式依赖（数据源在仓库创建完成后才查询）：

```json
"Properties": { "VaultId": { "Fn::GetAtt": ["<仓库逻辑 ID>", "VaultId"] } }
```

## 栈更新时的刷新策略

`RefreshOptions`（string，可选）：栈更新时数据源的刷新策略，官方枚举 `Always`、`Never`。`Never` 为从不刷新数据源；`Always` 的完整语义在离线摘要与官方页面抽取中均未完整给出，需要栈更新时重新读取仓库状态的场景，选值前查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)确认精确行为，不推断缺失语义。

## 条件查询

数据源可像普通资源一样携带 `Condition`，随环境开关决定是否执行查询；引用该数据源的模板输出应挂接同一条件，避免条件不成立时输出引用不存在的资源。最短局部片段（占位符示意，非完整模板）：

```json
"<数据源逻辑 ID>": {
  "Type": "DATASOURCE::HBR::Vault",
  "Condition": "<条件名>",
  "Properties": { "VaultId": { "Ref": "<参数逻辑 ID>" } }
}
```

## 读取结果

- `VaultId` 有双重身份：`Properties.VaultId` 是查询入参，`Fn::GetAtt` 的 `VaultId` 是查询输出，二者不可混淆。模板输出取仓库 ID 写作 `{"Fn::GetAtt": ["<数据源逻辑 ID>", "VaultId"]}`。
- 输出属性与 `ALIYUN::HBR::Vault` 为同一组，常用 `VaultId`、`VaultName`、`VaultType`、`StorageSize`、`VaultStatusMessage`、`RedundancyType`；完整清单、拼写边界与 `Ref` 注意事项见[创建备份仓库](knowledge://clouds/aliyun/products/hbr/create-vault.md)的输出说明及[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-hbr-vault)。

## 易错边界

- 把数据源当成创建资源：它不会创建或修复仓库；交付前确认 `VaultId` 来源正确（调用方参数或同栈仓库资源的输出）。
- 混淆查询入参 `Properties.VaultId` 与输出属性 `VaultId`。
- 条件查询时，引用数据源的输出未挂接同一条件。
- 查询不到仓库时，先核对传入的 `VaultId` 与仓库实际 ID 一致、来源参数或 `Fn::GetAtt` 目标正确，再按官方文档排查，不要靠改字段名或臆造属性绕过。
- 需要栈更新时刷新仓库状态，却未核实 `RefreshOptions` 的官方语义就选值。
