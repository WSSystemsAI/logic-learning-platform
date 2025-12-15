"""
Truth Tree (Semantic Tableaux) Solver

Implements the method of semantic tableaux for checking validity and
finding counterexamples in TFL and FOL.

A truth tree systematically explores all possible truth value assignments.
- If all branches close (contain a contradiction), the argument is valid.
- If any branch remains open, it provides a counterexample.
"""

from dataclasses import dataclass, field
from typing import Optional, Union
from enum import Enum

from .parser.tfl_parser import TFLParser, ASTNode, Atom, TruthValue, Negation, BinaryOp


class NodeStatus(Enum):
    OPEN = "open"
    CLOSED = "closed"
    CHECKED = "checked"


@dataclass
class TreeNode:
    """A node in the truth tree."""
    formula: ASTNode
    signed: bool  # True = formula is TRUE, False = formula is FALSE
    line_number: int
    source: str = ""  # Where this node came from
    status: NodeStatus = NodeStatus.OPEN
    checked: bool = False

    def to_dict(self) -> dict:
        sign = "T" if self.signed else "F"
        return {
            "line_number": self.line_number,
            "formula": f"{sign}: {self.formula.to_string()}",
            "source": self.source,
            "status": self.status.value,
            "checked": self.checked
        }


@dataclass
class Branch:
    """A branch in the truth tree."""
    nodes: list[TreeNode] = field(default_factory=list)
    is_closed: bool = False
    closure_reason: Optional[str] = None

    def add_node(self, node: TreeNode):
        self.nodes.append(node)

    def check_closure(self) -> bool:
        """Check if branch contains a contradiction."""
        # Look for P and ¬P, or T:φ and F:φ
        for i, node1 in enumerate(self.nodes):
            for node2 in self.nodes[i+1:]:
                # Same formula with opposite signs
                if (self._formulas_equal(node1.formula, node2.formula) and
                    node1.signed != node2.signed):
                    self.is_closed = True
                    self.closure_reason = f"Lines {node1.line_number} and {node2.line_number} contradict"
                    return True

                # Explicit contradiction: T:⊥ or F:⊤
                if isinstance(node1.formula, TruthValue):
                    if (node1.formula.value and not node1.signed) or \
                       (not node1.formula.value and node1.signed):
                        self.is_closed = True
                        self.closure_reason = f"Line {node1.line_number} is a contradiction"
                        return True

        return False

    def _formulas_equal(self, f1: ASTNode, f2: ASTNode) -> bool:
        return f1.to_string() == f2.to_string()

    def get_atoms(self) -> dict[str, bool]:
        """Get truth value assignments from an open branch."""
        assignments = {}
        for node in self.nodes:
            if isinstance(node.formula, Atom):
                assignments[node.formula.name] = node.signed
        return assignments

    def to_dict(self) -> dict:
        return {
            "nodes": [n.to_dict() for n in self.nodes],
            "is_closed": self.is_closed,
            "closure_reason": self.closure_reason,
            "assignments": self.get_atoms() if not self.is_closed else None
        }


@dataclass
class TruthTree:
    """Complete truth tree structure."""
    branches: list[Branch] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)

    def is_valid(self) -> bool:
        """Tree shows validity if all branches are closed."""
        return all(branch.is_closed for branch in self.branches)

    def get_counterexample(self) -> Optional[dict[str, bool]]:
        """Get a counterexample from an open branch."""
        for branch in self.branches:
            if not branch.is_closed:
                return branch.get_atoms()
        return None

    def to_dict(self) -> dict:
        return {
            "branches": [b.to_dict() for b in self.branches],
            "steps": self.steps,
            "is_valid": self.is_valid(),
            "counterexample": self.get_counterexample()
        }


class TruthTreeSolver:
    """
    Builds and solves truth trees for TFL arguments.
    """

    def __init__(self):
        self.parser = TFLParser()
        self.line_counter = 0

    def solve(self, premises: list[str], conclusion: str) -> TruthTree:
        """
        Build a truth tree to test validity of an argument.

        To test if premises ⊢ conclusion is valid:
        1. Assume premises are TRUE
        2. Assume conclusion is FALSE
        3. If all branches close, argument is valid
        """
        tree = TruthTree()
        self.line_counter = 0

        # Parse inputs
        parsed_premises = [self.parser.parse(p) for p in premises]
        parsed_conclusion = self.parser.parse(conclusion)

        # Create initial branch
        initial_branch = Branch()

        # Add premises as TRUE
        for premise in parsed_premises:
            self.line_counter += 1
            initial_branch.add_node(TreeNode(
                formula=premise,
                signed=True,
                line_number=self.line_counter,
                source="Premise"
            ))
            tree.steps.append(f"Line {self.line_counter}: T: {premise.to_string()} (Premise)")

        # Add conclusion as FALSE (negation for reductio)
        self.line_counter += 1
        initial_branch.add_node(TreeNode(
            formula=parsed_conclusion,
            signed=False,
            line_number=self.line_counter,
            source="Negated Conclusion"
        ))
        tree.steps.append(f"Line {self.line_counter}: F: {parsed_conclusion.to_string()} (Negated Conclusion)")

        tree.branches = [initial_branch]

        # Expand the tree
        self._expand_tree(tree)

        return tree

    def check_formula(self, formula: str) -> TruthTree:
        """
        Check if a formula is a tautology, contradiction, or contingent.
        """
        tree = TruthTree()
        self.line_counter = 0

        parsed = self.parser.parse(formula)

        # To check if φ is a tautology, assume F:φ and see if tree closes
        initial_branch = Branch()
        self.line_counter += 1
        initial_branch.add_node(TreeNode(
            formula=parsed,
            signed=False,
            line_number=self.line_counter,
            source="Assumption (testing for tautology)"
        ))
        tree.steps.append(f"Line {self.line_counter}: F: {parsed.to_string()} (Assumed false)")

        tree.branches = [initial_branch]
        self._expand_tree(tree)

        return tree

    def _expand_tree(self, tree: TruthTree):
        """Expand all branches until complete."""
        changed = True
        iterations = 0
        max_iterations = 100  # Prevent infinite loops

        while changed and iterations < max_iterations:
            changed = False
            iterations += 1

            new_branches = []
            for branch in tree.branches:
                if branch.is_closed:
                    new_branches.append(branch)
                    continue

                # Check for closure first
                if branch.check_closure():
                    new_branches.append(branch)
                    tree.steps.append(f"Branch closed: {branch.closure_reason}")
                    continue

                # Find an unchecked node to expand
                expanded = False
                for node in branch.nodes:
                    if not node.checked and self._can_expand(node):
                        result = self._expand_node(node, branch, tree)
                        node.checked = True
                        if result:
                            new_branches.extend(result)
                            changed = True
                            expanded = True
                            break
                        else:
                            new_branches.append(branch)
                            changed = True
                            expanded = True
                            break

                if not expanded:
                    new_branches.append(branch)

            tree.branches = new_branches

    def _can_expand(self, node: TreeNode) -> bool:
        """Check if a node can be expanded."""
        if isinstance(node.formula, Atom) or isinstance(node.formula, TruthValue):
            return False
        return True

    def _expand_node(
        self,
        node: TreeNode,
        branch: Branch,
        tree: TruthTree
    ) -> Optional[list[Branch]]:
        """
        Expand a node according to tree rules.

        Returns list of new branches, or None if expansion just adds to current branch.
        """
        formula = node.formula
        signed = node.signed

        # Negation rules
        if isinstance(formula, Negation):
            inner = formula.operand
            self.line_counter += 1

            # T:¬φ becomes F:φ, F:¬φ becomes T:φ
            new_node = TreeNode(
                formula=inner,
                signed=not signed,
                line_number=self.line_counter,
                source=f"¬ from line {node.line_number}"
            )
            branch.add_node(new_node)
            tree.steps.append(
                f"Line {self.line_counter}: {'T' if new_node.signed else 'F'}: "
                f"{inner.to_string()} (¬ from line {node.line_number})"
            )
            return None

        # Binary operator rules
        if isinstance(formula, BinaryOp):
            left = formula.left
            right = formula.right

            if formula.operator == "and":
                if signed:  # T: φ ∧ ψ - non-branching
                    self.line_counter += 1
                    line1 = self.line_counter
                    branch.add_node(TreeNode(
                        formula=left,
                        signed=True,
                        line_number=line1,
                        source=f"∧ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {line1}: T: {left.to_string()} (∧ from line {node.line_number})")

                    self.line_counter += 1
                    branch.add_node(TreeNode(
                        formula=right,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"∧ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: T: {right.to_string()} (∧ from line {node.line_number})")
                    return None

                else:  # F: φ ∧ ψ - branching
                    branch1 = Branch(nodes=branch.nodes.copy())
                    branch2 = Branch(nodes=branch.nodes.copy())

                    self.line_counter += 1
                    branch1.add_node(TreeNode(
                        formula=left,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"∧ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {left.to_string()} (∧ branch 1)")

                    self.line_counter += 1
                    branch2.add_node(TreeNode(
                        formula=right,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"∧ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {right.to_string()} (∧ branch 2)")

                    return [branch1, branch2]

            elif formula.operator == "or":
                if signed:  # T: φ ∨ ψ - branching
                    branch1 = Branch(nodes=branch.nodes.copy())
                    branch2 = Branch(nodes=branch.nodes.copy())

                    self.line_counter += 1
                    branch1.add_node(TreeNode(
                        formula=left,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"∨ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: T: {left.to_string()} (∨ branch 1)")

                    self.line_counter += 1
                    branch2.add_node(TreeNode(
                        formula=right,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"∨ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: T: {right.to_string()} (∨ branch 2)")

                    return [branch1, branch2]

                else:  # F: φ ∨ ψ - non-branching
                    self.line_counter += 1
                    branch.add_node(TreeNode(
                        formula=left,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"∨ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {left.to_string()} (∨ from line {node.line_number})")

                    self.line_counter += 1
                    branch.add_node(TreeNode(
                        formula=right,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"∨ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {right.to_string()} (∨ from line {node.line_number})")
                    return None

            elif formula.operator == "implies":
                if signed:  # T: φ → ψ - branching (same as F:φ ∨ T:ψ)
                    branch1 = Branch(nodes=branch.nodes.copy())
                    branch2 = Branch(nodes=branch.nodes.copy())

                    self.line_counter += 1
                    branch1.add_node(TreeNode(
                        formula=left,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"→ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {left.to_string()} (→ branch 1)")

                    self.line_counter += 1
                    branch2.add_node(TreeNode(
                        formula=right,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"→ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: T: {right.to_string()} (→ branch 2)")

                    return [branch1, branch2]

                else:  # F: φ → ψ - non-branching (T:φ and F:ψ)
                    self.line_counter += 1
                    branch.add_node(TreeNode(
                        formula=left,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"→ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: T: {left.to_string()} (→ from line {node.line_number})")

                    self.line_counter += 1
                    branch.add_node(TreeNode(
                        formula=right,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"→ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Line {self.line_counter}: F: {right.to_string()} (→ from line {node.line_number})")
                    return None

            elif formula.operator == "iff":
                if signed:  # T: φ ↔ ψ - branching (both true or both false)
                    branch1 = Branch(nodes=branch.nodes.copy())
                    branch2 = Branch(nodes=branch.nodes.copy())

                    self.line_counter += 1
                    l1 = self.line_counter
                    branch1.add_node(TreeNode(
                        formula=left,
                        signed=True,
                        line_number=l1,
                        source=f"↔ from line {node.line_number}"
                    ))
                    self.line_counter += 1
                    branch1.add_node(TreeNode(
                        formula=right,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"↔ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Lines {l1}-{self.line_counter}: T: both (↔ branch 1)")

                    self.line_counter += 1
                    l2 = self.line_counter
                    branch2.add_node(TreeNode(
                        formula=left,
                        signed=False,
                        line_number=l2,
                        source=f"↔ from line {node.line_number}"
                    ))
                    self.line_counter += 1
                    branch2.add_node(TreeNode(
                        formula=right,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"↔ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Lines {l2}-{self.line_counter}: F: both (↔ branch 2)")

                    return [branch1, branch2]

                else:  # F: φ ↔ ψ - branching (one true, one false)
                    branch1 = Branch(nodes=branch.nodes.copy())
                    branch2 = Branch(nodes=branch.nodes.copy())

                    self.line_counter += 1
                    l1 = self.line_counter
                    branch1.add_node(TreeNode(
                        formula=left,
                        signed=True,
                        line_number=l1,
                        source=f"↔ from line {node.line_number}"
                    ))
                    self.line_counter += 1
                    branch1.add_node(TreeNode(
                        formula=right,
                        signed=False,
                        line_number=self.line_counter,
                        source=f"↔ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Lines {l1}-{self.line_counter}: T:left, F:right (↔ branch 1)")

                    self.line_counter += 1
                    l2 = self.line_counter
                    branch2.add_node(TreeNode(
                        formula=left,
                        signed=False,
                        line_number=l2,
                        source=f"↔ from line {node.line_number}"
                    ))
                    self.line_counter += 1
                    branch2.add_node(TreeNode(
                        formula=right,
                        signed=True,
                        line_number=self.line_counter,
                        source=f"↔ from line {node.line_number}"
                    ))
                    tree.steps.append(f"Lines {l2}-{self.line_counter}: F:left, T:right (↔ branch 2)")

                    return [branch1, branch2]

        return None
