# 迁移既有工作空间与资源组绑定

返回[大数据开发治理平台 DataWorks 产品入口](knowledge://clouds/aliyun/products/dataworks/dataworks.md)。创建、字段与引用边界见[工作空间与资源组关联](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md)。

## 既有绑定迁移决策

**前置检查顺序**：诉求分类（配置入栈／改绑／归属不明）→ 取值与类型 → 归属证据 → 能力核实 → 旧关联与下游 → 分支处置 → 移除语义 → 验收依据；缺项就停在仅引用或保留。

先分清诉求：**配置入栈**是把外部流程已建立的绑定写进栈描述，须先核实接管/导入能力，未核实不声明关联来接管；**改绑**是更换绑定的工作空间或资源组，因两项输入均不可更新，只能按新建关联安排，不原地更新。关联是创建型资源，不是查询或导入入口，声明关联不等于接管既有绑定。

**不适用**：未上线草稿、从未部署的旧模板改写或栈本次新增绑定属新建，直读[创建前定稿](knowledge://clouds/aliyun/products/dataworks/workspace-resource-group-relation.md#创建前定稿两项必填输入)或按入口结论成稿，不做迁移盘点；模板迁到交付阶段本身不是既有绑定迁移。

逐项前置检查：

1. **绑定双方取值与类型**：确认整数型工作空间 ID 与 String 资源组唯一标识；空间 ID 回到 Project 创建返回或已确认的外部来源核对，资源组标识可来自外部已确认值或同栈 `ALIYUN::DataWorks::ResourceGroup` 的 `Id`，创建条件见[创建 DataWorks 通用资源组](knowledge://clouds/aliyun/products/dataworks/create-resource-group.md)，不凭格式或名称猜测。
2. **归属证据**：产品侧是否确有该绑定（看实际绑定现状，不看旧模板里的声明）；绑定与关联声明的归属是本栈、外部流程还是不明，不明按外部处理；栈内是否已声明同一绑定对。
3. **能力核实，未核实不承诺接管**：既有绑定的查询与导入纳管、对已绑定组合重复声明的结果（幂等、报错还是新增关系）、删栈或移除声明是否解绑、产品侧直接改绑与绑定查询入口，官方摘录均未说明。操作前查[当前资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-resourcegrouprelation)与[支持偏差检测和资源导入的资源类型](https://help.aliyun.com/zh/ros/user-guide/resource-types-that-support-drift-detection-and-resource-import)，核对允许更新标记，并从[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)核对产品侧实际绑定与归属。核实前默认保留既有绑定、仅引用已确认标识，不为“纳管”对已绑定组合补声明关联，不据假设删除、重建或重复声明既有资源。
4. **旧关联处置与下游影响**：旧关联保留还是移交，依赖该绑定的任务与资源是否要改绑，切换、验证与回滚窗口是否具备；按条件创建时资源与输出条件一致。
5. **按诉求分支**：配置入栈在完成上述核对且能力核实允许后才声明。**改绑走新建，不走更新**：创建前一次定稿新的空间 ID 与资源组唯一标识（新逻辑 ID 或新栈）。删除旧关联是否解绑未核实，先核实删除语义与产品侧改绑路径，经业务确认后再处置；不把删栈当解绑手段，也不“先更新失败再删栈重建”。
6. **移除声明或删栈前先核实语义**：先按[资源与 `DeletionPolicy` 说明](https://help.aliyun.com/zh/ros/user-guide/resources)、[从资源栈移除资源](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)确认动作，再用更改集审阅是保留、替换还是删除；`Retain` 只保留资源本身，不证明产品侧绑定关系保留，也不是已核实的解绑保护，接管与保护清单见[迁移既有 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/migrate-workspace.md)。无法确认时不动既有声明。
7. **迁移验收依据**：以产品侧绑定现状为准，不用栈输出。该类型无 `Fn::GetAtt` 返回值，输入参数回显、栈创建成功与栈事件都不证明绑定已生效、已接管或已变更；从[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)确认绑定查询入口，核对空间当前绑定的资源组与预期一致后才算完成。
