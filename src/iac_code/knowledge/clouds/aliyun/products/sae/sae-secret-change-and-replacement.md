# SAE 保密字典：凭据轮换、改名与替换保护

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，承接 `ALIYUN::SAE::Secret` 的凭据轮换、改名、改类型、迁移命名空间与更新后不生效排查。新建接线、必填项、`Data` 包裹与输出见[保密字典配置与排查](knowledge://clouds/aliyun/products/sae/sae-secret-troubleshooting.md)；用途与材料是否匹配回入口选型门。允许更新范围已对照[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-secret)核实，据此分流，官方链接只作出处。

## 何时采用

只换 `SecretData` 的凭据轮换、改名、改类型、迁移命名空间，或栈更新成功但应用侧没生效时读本页；纯新建任务不预读。

## 允许更新范围与分流

仅 `SecretData` 允许更新；轮换、改名、改类型或迁移命名空间按下表分流。

| 属性 | 允许更新 | 操作决策 |
|---|---|---|
| `SecretData` | 是 | 可原地轮换；保持名称、类型、命名空间原值，核对 `Data` 包裹格式与取值确实变化，再核对下游引用。 |
| `SecretName` | 否 | 改名按新建或替换规划。 |
| `SecretType` | 否 | 改类型先按入口选型门做用途与材料双匹配，再按新建或替换规划。 |
| `NamespaceId` | 否 | 迁移先核对目标命名空间与应用影响，再按新建或替换规划；目标写法随默认/自定义命名空间切换，不沿用旧值。 |

## 替换规划与旧实例保护

含任一不可更新属性的整次更新落入替换预案，不与单纯轮换混同。先用更改集预览确认更新行为与影响（`SecretId` 是否变化、旧实例删除、下游引用与应用拉取凭据）（[CreateChangeSet](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-createchangeset)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）；可接受替换时直接改属性，不能接受中断时在栈内新增 Secret 承载新名称/类型/命名空间，先切换下游引用并确认应用侧改用新凭据，再移除旧资源。需保留旧实例时按[迁入与保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)的资源级 `DeletionPolicy: Retain`（不写入 `Properties`）与栈级保护机制处理。替换致 `SecretId` 变化时重新核对引用旧 ID 的输出与下游资源，`NamespaceId` 输出用于确认归属。

## 更新后没生效的排查顺序

更新后没生效按顺序确认：改的是否确为 `SecretData`（改名、类型或换命名空间不属于原地更新）→ 更改集是否已执行、栈事件是否成功 → 应用侧是否重新部署/拉取镜像。Secret 更新与应用重新拉取镜像/部署的联动官方摘录未覆盖，不假设栈更新成功即应用侧凭据生效，先查[SAE 官方文档](https://help.aliyun.com/zh/sae/)的部署与镜像文档。
